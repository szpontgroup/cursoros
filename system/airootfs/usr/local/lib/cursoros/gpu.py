"""Wykrywanie kart NVIDIA przez /sys (bez dodatkowych programów)."""
from pathlib import Path

NVIDIA = 0x10de
# nvidia-open obsługuje Turing i nowsze; ich ID zaczynają się od 0x1e00.
FIRST_OPEN_ID = 0x1e00
PACKAGES = ["nvidia-open", "nvidia-utils", "egl-wayland", "libva-nvidia-driver"]


def detect(root=Path("/sys/bus/pci/devices")):
    """(sterownik, hybryda): sterownik to "open", "old" albo None."""
    ids, other = [], False
    for dev in Path(root).glob("*"):
        try:
            kind, vendor, device = (int((dev / name).read_text(), 16)
                                    for name in ("class", "vendor", "device"))
        except (OSError, ValueError):
            continue
        if kind >> 16 != 0x03:          # tylko karty graficzne
            continue
        if vendor == NVIDIA:
            ids.append(device)
        elif vendor in (0x8086, 0x1002):
            other = True
    if not ids:
        return None, False
    driver = "open" if any(i >= FIRST_OPEN_ID for i in ids) else "old"
    return driver, other
