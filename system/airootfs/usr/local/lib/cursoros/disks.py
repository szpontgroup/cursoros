"""Wykrywanie dysków i partycji (wspólne dla okna i backendu)."""
import json
import subprocess

COLUMNS = "PATH,TYPE,SIZE,MODEL,FSTYPE,LABEL,PARTTYPE,PTTYPE,MOUNTPOINTS,RO"
ESP_GUID = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
BIOS_BOOT_GUID = "21686148-6449-6e6f-744e-656564454649"
MIN_BYTES = 20 * 1024**3


def scan():
    out = subprocess.run(["lsblk", "-J", "-b", "-o", COLUMNS],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["blockdevices"]


def walk(dev):
    yield dev
    for child in dev.get("children") or []:
        yield from walk(child)


def mounts(dev):
    return [m for d in walk(dev) for m in (d.get("mountpoints") or []) if m]


def is_live_medium(dev):
    for d in walk(dev):
        if d.get("fstype") == "iso9660" or (d.get("label") or "").startswith("CURSOROS"):
            return True
    return any(m.startswith("/run/archiso") for m in mounts(dev))


def target_disks(tree):
    return [d for d in tree
            if d["type"] == "disk" and not d.get("ro") and not is_live_medium(d)
            and not d["path"].startswith(("/dev/zram", "/dev/fd"))]


def partitions(disk):
    return [c for c in disk.get("children") or [] if c["type"] == "part"]


def is_esp(part):
    return (part.get("parttype") or "").lower() in (ESP_GUID, "0xef") and part.get("fstype") == "vfat"


def human(size):
    return f"{size / 1024**3:.1f} GiB"
