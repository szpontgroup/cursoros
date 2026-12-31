"""Instalacja CursorOS. Uruchamiane jako root, konfiguracja w JSON na stdin."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import disks
import gpu

MNT = Path("/mnt")
SHARE = Path("/usr/share/cursoros")
LOG = Path("/var/log/cursoros-install.log")

CONSOLE_KEYMAPS = {"pl": "pl", "us": "us", "gb": "uk", "de": "de-latin1", "fr": "fr",
                   "es": "es", "it": "it", "cz": "cz-lat2", "ua": "ua-utf", "pt": "pt-latin1"}
LOCALES = ["pl_PL", "en_US", "en_GB", "de_DE", "fr_FR", "es_ES", "it_IT",
           "cs_CZ", "uk_UA", "pt_PT"]
RESERVED = {"root", "live", "greeter", "bin", "daemon", "mail", "ftp", "http", "nobody",
            "dbus", "git", "wheel", "audio", "video", "input", "sys", "adm", "users"}


PACKAGE_RE = re.compile(r"[a-z0-9@_+][a-z0-9@._+-]*")
FLATPAK_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}")
HOME_FS = {"ext4", "btrfs", "xfs"}
GIB = 1024**3


class InstallError(Exception):
    pass


def emit(line):
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def step(percent, key):
    emit(f"@@STEP {percent} {key}")


def run(*cmd, stdin=None, check=True):
    emit("$ " + " ".join(map(str, cmd)))
    proc = subprocess.Popen(list(map(str, cmd)), stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    if stdin:
        proc.stdin.write(stdin)
        proc.stdin.close()
    for line in proc.stdout:
        emit(line.rstrip())
    if proc.wait() != 0 and check:
        raise InstallError(f"{cmd[0]}: exit {proc.returncode}")
    return proc.returncode


def chroot(*cmd, **kw):
    return run("arch-chroot", MNT, *cmd, **kw)


def write(path, text, mode=0o644):
    target = MNT / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    target.chmod(mode)


def validate(cfg, tree, uefi):
    """Wszystkie sprawdzenia PRZED jakąkolwiek zmianą na dysku."""
    if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", cfg.get("username", "")) or cfg["username"] in RESERVED:
        raise InstallError("invalid username")
    if not cfg.get("password") or any(c in cfg["password"] for c in "\r\n"):
        raise InstallError("invalid password")
    if not re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9-]{0,62})", cfg.get("hostname", "")):
        raise InstallError("invalid hostname")
    if cfg.get("locale") not in LOCALES or cfg.get("keyboard") not in CONSOLE_KEYMAPS:
        raise InstallError("invalid language or keyboard")
    zone = Path("/usr/share/zoneinfo") / cfg.get("timezone", "")
    if ".." in cfg.get("timezone", "") or not zone.is_file():
        raise InstallError("invalid timezone")

    for name in cfg.get("packages", []):
        if not PACKAGE_RE.fullmatch(name):
            raise InstallError(f"invalid package name: {name}")
    for app in cfg.get("flatpaks", []):
        if not FLATPAK_RE.fullmatch(app):
            raise InstallError(f"invalid Flatpak ID: {app}")

    allowed = disks.target_disks(tree)
    if cfg.get("mode") == "disk":
        disk = next((d for d in allowed if d["path"] == cfg.get("disk")), None)
        if disk is None:
            raise InstallError("disk not available")
        if disks.mounts(disk):
            raise InstallError("disk is in use (unmount it / swapoff first)")
        if disk["size"] < disks.MIN_BYTES:
            raise InstallError("disk smaller than 20 GiB")
        root_gib = cfg.get("root_gib")
        if root_gib is not None:
            if not isinstance(root_gib, int) or root_gib < 25:
                raise InstallError("system partition must be at least 25 GiB")
            if disk["size"] < (root_gib + 12) * GIB:
                raise InstallError("not enough space left for /home")
        return disk, None, None, None

    if cfg.get("mode") != "partition":
        raise InstallError("invalid mode")
    every = [p for d in allowed for p in disks.partitions(d)]

    def pick(path, minimum, what):
        part = next((p for p in every if p["path"] == path), None)
        if part is None:
            raise InstallError(f"{what}: partition not available")
        if disks.mounts(part):
            raise InstallError(f"{what}: partition is in use")
        if disks.is_esp(part) or (part.get("parttype") or "").lower() == disks.BIOS_BOOT_GUID:
            raise InstallError(f"{what}: this is a boot partition")
        if part["size"] < minimum:
            raise InstallError(f"{what}: partition too small")
        return part

    part = pick(cfg.get("partition"), disks.MIN_BYTES, "system")
    disk = next(d for d in allowed if part in disks.partitions(d))
    home = None
    if cfg.get("home"):
        if cfg["home"] == part["path"]:
            raise InstallError("/home and system must be different partitions")
        home = pick(cfg["home"], 5 * GIB, "/home")
        if not cfg.get("format_home") and home.get("fstype") not in HOME_FS:
            raise InstallError("/home to keep must be ext4, btrfs or xfs")
    esp = None
    if uefi:
        esp = next((p for p in every if p["path"] == cfg.get("esp") and disks.is_esp(p)), None)
        if esp is None:
            raise InstallError("select an existing EFI partition")
    elif disk.get("pttype") == "gpt" and not any(
            (p.get("parttype") or "").lower() == disks.BIOS_BOOT_GUID for p in disks.partitions(disk)):
        raise InstallError("BIOS + GPT needs a 1 MiB 'BIOS boot' partition")
    return disk, part, esp, home


def prepare_packages(extra):
    step(3, "network")
    run("systemctl", "start", "pacman-init.service")
    if run("pacman", "-Sy", "--noconfirm", "--needed", "archlinux-keyring", check=False) != 0:
        raise InstallError("cannot download packages - check the internet connection")
    packages = [p for p in (SHARE / "target-packages.txt").read_text().split() if p]
    packages += [p for p in extra if p not in packages]
    with tempfile.TemporaryDirectory() as db:
        os.chmod(db, 0o755)     # pacman 7 pobiera jako użytkownik "alpm", musi tu wejść
        run("pacman", "-Sy", "--dbpath", db, "--logfile", "/dev/null")
        out = subprocess.run(["pacman", "-Sp", "--dbpath", db, "--print-format", "%n", *packages],
                             capture_output=True, text=True)
        if out.returncode != 0:
            raise InstallError("package not found: " + out.stderr.strip())
    return packages, len(out.stdout.split())


def partition_disk(disk, root_gib):
    step(8, "partition")
    dev = disk["path"]
    for part in disks.partitions(disk):
        run("wipefs", "-af", part["path"], check=False)
    run("wipefs", "-af", dev)
    run("sgdisk", "--zap-all", dev)
    layout = ["-n1:0:+1M", "-t1:ef02", "-n2:0:+1G", "-t2:ef00"]
    if root_gib:
        layout += [f"-n3:0:+{root_gib}G", "-t3:8304", "-n4:0:0", "-t4:8302"]
    else:
        layout += ["-n3:0:0", "-t3:8304"]
    run("sgdisk", *layout, dev)
    run("partprobe", dev)
    run("udevadm", "settle")
    fresh = next(d for d in disks.scan() if d["path"] == dev)
    parts = sorted(disks.partitions(fresh), key=lambda p: int(re.search(r"\d+$", p["path"]).group()))
    esp, root = parts[1]["path"], parts[2]["path"]
    run("mkfs.fat", "-F32", "-n", "EFI", esp)
    return root, esp, parts[3]["path"] if root_gib else None


def pacstrap(packages, total):
    step(15, "packages")
    proc = subprocess.Popen(["pacstrap", "-K", str(MNT), *packages], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    downloaded = installed = 0
    last = 15
    for line in proc.stdout:
        line = line.rstrip()
        emit(line)
        if line.endswith("downloading..."):
            downloaded += 1
        elif re.match(r"(\(\s*\d+/\d+\) )?(installing|reinstalling) ", line):
            installed += 1
        percent = 15 + int(35 * min(downloaded / total, 1) + 30 * min(installed / total, 1))
        if percent > last:
            last = percent
            step(percent, "packages")
    if proc.wait() != 0:
        raise InstallError("pacstrap failed")


def configure(cfg):
    step(82, "configure")
    fstab = subprocess.run(["genfstab", "-U", str(MNT)], capture_output=True, text=True, check=True).stdout
    with (MNT / "etc/fstab").open("a") as f:
        f.write(fstab)

    lang = cfg["locale"] + ".UTF-8"
    wanted = {lang, "en_US.UTF-8"}
    write("/etc/locale.gen", "".join(f"{loc} UTF-8\n" for loc in sorted(wanted)))
    chroot("locale-gen")
    write("/etc/locale.conf", f"LANG={lang}\n")
    chroot("ln", "-sfn", f"/usr/share/zoneinfo/{cfg['timezone']}", "/etc/localtime")
    chroot("hwclock", "--systohc", check=False)
    name = cfg["hostname"]
    write("/etc/hostname", name + "\n")
    write("/etc/hosts", f"127.0.0.1 localhost\n::1 localhost\n127.0.1.1 {name}\n")
    write("/etc/systemd/zram-generator.conf", "[zram0]\nzram-size = min(ram / 2, 8192)\n")

    # wygląd CursorOS
    step(84, "desktop")
    shutil.copytree("/etc/skel/.config", MNT / "etc/skel/.config", dirs_exist_ok=True)
    write("/etc/skel/.config/hypr/local.lua", f'return {{ kb_layout = "{cfg["keyboard"]}" }}\n')
    shutil.copytree("/usr/share/backgrounds/cursoros", MNT / "usr/share/backgrounds/cursoros", dirs_exist_ok=True)
    (MNT / "usr/share/cursoros").mkdir(parents=True, exist_ok=True)
    for name in ("os-release", "logo.png"):
        shutil.copy(SHARE / name, MNT / "usr/share/cursoros" / name)
    release_cmd = "/usr/bin/cp --remove-destination /usr/share/cursoros/os-release /etc/os-release"
    chroot(*release_cmd.split())
    write("/etc/pacman.d/hooks/cursoros-release.hook",
          "[Trigger]\nOperation = Install\nOperation = Upgrade\nType = Package\nTarget = filesystem\n\n"
          f"[Action]\nWhen = PostTransaction\nExec = {release_cmd}\n")

    shutil.copy("/usr/local/bin/cursoros-display", MNT / "usr/local/bin/cursoros-display")
    (MNT / "usr/local/bin/cursoros-display").chmod(0o755)
    write("/etc/greetd/config.toml",
          '[terminal]\nvt = 1\n\n[default_session]\ncommand = "/usr/bin/noctalia-greeter-session"\n'
          'user = "greeter"\n')
    greeter = (SHARE / "greeter.toml").read_text() + f'\n[keyboard]\nlayout = "{cfg["keyboard"]}"\n'
    write("/var/lib/noctalia-greeter/greeter.toml", greeter)
    chroot("chown", "-R", "greeter:greeter", "/var/lib/noctalia-greeter")

    step(90, "user")
    user = cfg["username"]
    existed = (MNT / "home" / user).is_dir()
    chroot("useradd", "-m", "-G", "wheel,video,input", "-s", "/bin/bash", user)
    if existed:  # zachowane /home: stare pliki zostają, dokładamy tylko brakujące ustawienia
        chroot("cp", "-a", "--update=none", "/etc/skel/.", f"/home/{user}/")
        chroot("chown", "-R", f"{user}:{user}", f"/home/{user}")
    chroot("chpasswd", stdin=f"{user}:{cfg['password']}\n")
    chroot("passwd", "-l", "root")
    write("/etc/sudoers.d/10-wheel", "%wheel ALL=(ALL:ALL) ALL\n", 0o440)

    step(93, "services")
    chroot("systemctl", "enable", "NetworkManager", "bluetooth", "greetd",
           "systemd-timesyncd", "power-profiles-daemon", "fstrim.timer")


def splash():
    """Ekran ładowania po instalacji: motyw Plymouth + initramfs."""
    step(86, "splash")
    shutil.copytree("/usr/share/plymouth/themes/cursoros", MNT / "usr/share/plymouth/themes/cursoros",
                    dirs_exist_ok=True)
    write("/etc/plymouth/plymouthd.conf", Path("/etc/plymouth/plymouthd.conf").read_text())
    conf = MNT / "etc/mkinitcpio.conf"
    text = conf.read_text()
    if not re.search(r"^HOOKS=.*\bplymouth\b", text, flags=re.M):
        text, found = re.subn(r"^(HOOKS=\(.*?\b(?:systemd|udev)\b)", r"\1 plymouth", text, count=1, flags=re.M)
        if not found:
            emit("@@WARN Plymouth")
        conf.write_text(text)
    chroot("mkinitcpio", "-P")


def nvidia(hybrid):
    """Ustawienia po instalacji nvidia-open. Wywoływane przed mkinitcpio -P (splash).

    Na laptopie z dwiema kartami obraz daje Intel/AMD, więc nic nie zmieniamy:
    nvidia-utils sam blokuje nouveau, a DRM KMS jest domyślnie włączony.
    """
    if hybrid:
        return
    conf = MNT / "etc/mkinitcpio.conf"
    text = conf.read_text()
    text = re.sub(r"^(HOOKS=\(.*?)\s+kms\b", r"\1", text, count=1, flags=re.M)  # bez nouveau
    text = re.sub(r"^MODULES=\((.*?)\)",
                  lambda m: "MODULES=(" + " ".join(dict.fromkeys(
                      m.group(1).split() + ["nvidia", "nvidia_modeset", "nvidia_uvm", "nvidia_drm"])) + ")",
                  text, count=1, flags=re.M)
    conf.write_text(text)
    write("/etc/pacman.d/hooks/cursoros-nvidia.hook",
          "[Trigger]\nOperation = Install\nOperation = Upgrade\nType = Package\nTarget = nvidia-open\n\n"
          "[Action]\nDescription = NVIDIA initramfs\nDepends = mkinitcpio\nWhen = PostTransaction\n"
          "Exec = /usr/bin/mkinitcpio -P\n")
    write("/etc/cursoros-nvidia", "")       # hyprland.lua ustawia wtedy zmienne NVIDIA


def flatpaks(apps):
    """Flathub + wybrane aplikacje. Błąd tutaj nie przerywa instalacji."""
    step(88, "flatpak")
    if chroot("flatpak", "remote-add", "--system", "--if-not-exists", "flathub",
              "https://dl.flathub.org/repo/flathub.flatpakrepo", check=False) != 0:
        emit("@@WARN Flathub")
        return
    for app in apps:
        if chroot("flatpak", "install", "--system", "--noninteractive", "-y", "flathub", app,
                  check=False) != 0:
            emit(f"@@WARN {app}")


def copy_network():
    """Sieć Wi-Fi zapisana w instalatorze działa też po instalacji."""
    source = Path("/etc/NetworkManager/system-connections")
    target = MNT / "etc/NetworkManager/system-connections"
    for profile in source.glob("*.nmconnection"):
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy(profile, target / profile.name)
        (target / profile.name).chmod(0o600)


def bootloader(disk, uefi, whole_disk):
    step(95, "bootloader")
    grub = MNT / "etc/default/grub"
    text = grub.read_text()
    text = re.sub(r"^GRUB_DISTRIBUTOR=.*$", 'GRUB_DISTRIBUTOR="CursorOS"', text, flags=re.M)
    text = re.sub(r'^GRUB_CMDLINE_LINUX_DEFAULT="(.*)"$',
                  lambda m: 'GRUB_CMDLINE_LINUX_DEFAULT="' +
                  " ".join(dict.fromkeys(m.group(1).split() + ["quiet", "splash"])) + '"',
                  text, flags=re.M)
    text = re.sub(r"^GRUB_GFXMODE=.*$", "GRUB_GFXMODE=1920x1080x32,auto", text, flags=re.M)
    text += "\nGRUB_DISABLE_OS_PROBER=false\n"
    grub.write_text(text)
    if uefi:
        base = ["grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi"]
        chroot(*base, "--bootloader-id=CursorOS")
        if whole_disk:
            chroot(*base, "--removable")
    else:
        chroot("grub-install", "--target=i386-pc", disk["path"])
    chroot("grub-mkconfig", "-o", "/boot/grub/grub.cfg")


def install(cfg):
    uefi = Path("/sys/firmware/efi").is_dir()
    if subprocess.run(["mountpoint", "-q", str(MNT)]).returncode == 0:
        raise InstallError("/mnt is already mounted")
    validate(cfg, disks.scan(), uefi)
    driver, hybrid = gpu.detect()
    use_nvidia = driver == "open" and cfg.get("nvidia", True)
    extra = cfg.get("packages", []) + (gpu.PACKAGES if use_nvidia else [])
    packages, total = prepare_packages(extra)   # najpierw sieć, dopiero potem kasowanie

    # stan dysków mógł się zmienić w trakcie pobierania
    disk, part, esp_part, home_part = validate(cfg, disks.scan(), uefi)
    try:
        if cfg["mode"] == "disk":
            root, esp, home = partition_disk(disk, cfg.get("root_gib"))
            format_home = home is not None
        else:
            step(8, "partition")
            root, esp = part["path"], esp_part["path"] if esp_part else None
            home = home_part["path"] if home_part else None
            format_home = bool(home and cfg.get("format_home"))
        step(12, "format")
        run("mkfs.ext4", "-F", "-L", "CursorOS", root)
        if format_home:
            run("mkfs.ext4", "-F", "-L", "home", home)
        run("mount", root, MNT)
        if home:
            (MNT / "home").mkdir(exist_ok=True)
            run("mount", home, MNT / "home")
        if uefi:
            (MNT / "boot/efi").mkdir(parents=True, exist_ok=True)
            run("mount", "-o", "umask=0077", esp, MNT / "boot/efi")
        write("/etc/vconsole.conf",
              f"KEYMAP={CONSOLE_KEYMAPS[cfg['keyboard']]}\nXKBLAYOUT={cfg['keyboard']}\n")
        pacstrap(packages, total)
        configure(cfg)
        copy_network()
        if use_nvidia:
            nvidia(hybrid)
        splash()
        flatpaks(cfg.get("flatpaks", []))
        bootloader(disk, uefi, cfg["mode"] == "disk")
        step(99, "finish")
        shutil.copy(LOG, MNT / "var/log/cursoros-install.log")
        run("sync")
    finally:
        run("umount", "-R", MNT, check=False)
    step(100, "finish")


def main():
    if os.geteuid() != 0:
        sys.exit("run as root")
    if not Path("/run/cursoros-live").exists():
        sys.exit("the installer only runs from the CursorOS live medium")
    LOG.write_text("")
    LOG.chmod(0o600)
    try:
        install(json.load(sys.stdin))
    except Exception as exc:  # okno musi dostać każdy błąd
        emit(f"@@ERROR {exc}")
        sys.exit(1)
    emit("@@DONE")


if __name__ == "__main__":
    main()
