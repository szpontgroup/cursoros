"""Wi-Fi / Ethernet przez nmcli."""
import re
import subprocess
import urllib.request

TEST_URL = "https://geo.mirror.pkgbuild.com/"


def nmcli(*args, sudo=False, stdin=None, timeout=45):
    cmd = (["sudo", "-n"] if sudo else []) + ["nmcli", *args]
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout)


def fields(line):
    """Dzieli wiersz `nmcli -t` (dwukropki w wartościach są poprzedzone ukośnikiem)."""
    return [re.sub(r"\\(.)", r"\1", f) for f in re.split(r"(?<!\\):", line)]


def online():
    try:
        urllib.request.urlopen(urllib.request.Request(TEST_URL, method="HEAD"), timeout=6).close()
        return True
    except OSError:
        return False


def parse_networks(text):
    best = {}
    for line in text.splitlines():
        parts = fields(line)
        if len(parts) < 4 or not parts[3]:
            continue
        used, signal, security, ssid = parts[:4]
        net = {"ssid": ssid, "signal": int(signal or 0), "secure": security not in ("", "--"),
               "used": used == "*"}
        old = best.get(ssid)
        if not old or net["used"] or (net["signal"] > old["signal"] and not old["used"]):
            best[ssid] = net
    return sorted(best.values(), key=lambda n: (not n["used"], -n["signal"]))


def status():
    """Zwraca {wifi: czy jest adapter, cable: czy kabel działa, online, networks}."""
    try:
        devices = [fields(l) for l in nmcli("-t", "-f", "DEVICE,TYPE,STATE", "device").stdout.splitlines()]
        wifi = any(d[1] == "wifi" for d in devices if len(d) > 2)
        cable = any(d[1] == "ethernet" and d[2].startswith("connected") for d in devices if len(d) > 2)
        networks = []
        if wifi:
            nmcli("radio", "wifi", "on", sudo=True)
            out = nmcli("-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID", "device", "wifi", "list",
                        "--rescan", "yes").stdout
            networks = parse_networks(out)
    except (OSError, subprocess.TimeoutExpired):
        wifi, cable, networks = False, False, []
    return {"wifi": wifi, "cable": cable, "online": online(), "networks": networks}


def connect(ssid, password):
    """Łączy z siecią; hasło idzie przez stdin, nie przez listę procesów."""
    args = ["--ask"] if password else []
    try:
        result = nmcli(*args, "device", "wifi", "connect", ssid, sudo=True,
                       stdin=password + "\n" if password else None)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    return "" if result.returncode == 0 else (result.stderr or result.stdout).strip().splitlines()[-1]
