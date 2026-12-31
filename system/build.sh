#!/usr/bin/env bash
# Buduje out/cursoros-*.iso. Uruchom na Arch Linux jako root:  sudo ./build.sh
set -euo pipefail
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
releng=/usr/share/archiso/configs/releng

[[ $EUID -eq 0 ]] || { echo "Uruchom jako root: sudo ./build.sh"; exit 1; }
command -v mkarchiso >/dev/null || { echo "Brak archiso: pacman -S archiso"; exit 1; }

tmp=$(mktemp -d /var/tmp/cursoros.XXXXXX)
chmod 755 "$tmp"                           # pacman (użytkownik alpm) musi tu wejść
trap 'rm -rf --one-file-system "$tmp"' EXIT
profile=$tmp/profile
cp -a "$releng" "$profile"                 # oficjalna baza live ISO Archa
cp -a "$here/airootfs/." "$profile/airootfs/"

{ cat "$releng/packages.x86_64"; grep -v '^#' "$here/packages.x86_64"; } | sed '/^$/d' | sort -u \
  > "$profile/packages.x86_64"

# usługi: zamiast iwd/networkd/sshd z releng -> NetworkManager, greetd
sysd=$profile/airootfs/etc/systemd/system
rm -rf "$sysd/getty@tty1.service.d" "$sysd/cloud-init.target.wants" "$profile/airootfs/etc/systemd/network" \
       "$sysd/systemd-networkd-wait-online.service.d" "$sysd/network-online.target.wants"
find "$sysd" \( -name 'iwd.service' -o -name 'sshd.service' -o -name 'systemd-networkd*' \
     -o -name 'dbus-org.freedesktop.network1.service' -o -name 'livecd-talk.service' \
     -o -name 'choose-mirror.service' -o -name 'ModemManager.service' \
     -o -name 'dbus-org.freedesktop.ModemManager1.service' \) -delete
mkdir -p "$sysd/multi-user.target.wants" "$sysd/bluetooth.target.wants"
ln -sf /usr/lib/systemd/system/NetworkManager.service "$sysd/multi-user.target.wants/"
ln -sf /usr/lib/systemd/system/bluetooth.service "$sysd/bluetooth.target.wants/"
ln -sf /usr/lib/systemd/system/bluetooth.service "$sysd/dbus-org.bluez.service"
ln -sf /usr/lib/systemd/system/greetd.service "$sysd/display-manager.service"
ln -sf /etc/systemd/system/cursoros-live.service "$sysd/multi-user.target.wants/"

# nazwa w menu startowym
sed -i 's/Arch Linux install medium/CursorOS Live/g; s/Arch Linux/CursorOS/g' \
  "$profile"/efiboot/loader/entries/*.conf "$profile"/syslinux/*.cfg
cp "$here/airootfs/usr/share/cursoros/boot.png" "$profile/syslinux/splash.png"

# ekran ładowania (Plymouth) przy starcie z USB
sed -i '/^HOOKS=/s/\budev\b/udev kms plymouth/' "$profile/airootfs/etc/mkinitcpio.conf.d/archiso.conf"
sed -i '/archisobasedir=/s/$/ quiet splash/' "$profile"/efiboot/loader/entries/*.conf "$profile"/syslinux/*.cfg

sed -i -e 's/^iso_name=.*/iso_name="cursoros"/' \
       -e 's/^iso_label=.*/iso_label="CURSOROS_$(date +%Y%m)"/' \
       -e 's/^iso_publisher=.*/iso_publisher="CursorOS"/' \
       -e 's/^iso_application=.*/iso_application="CursorOS Live"/' "$profile/profiledef.sh"
cat >> "$profile/profiledef.sh" <<'PERMS'
file_permissions["/etc/sudoers.d"]="0:0:750"
file_permissions["/etc/sudoers.d/10-cursoros-live"]="0:0:440"
file_permissions["/usr/local/bin/cursoros-installer"]="0:0:755"
file_permissions["/usr/local/bin/cursoros-install-backend"]="0:0:755"
file_permissions["/usr/local/bin/cursoros-live-setup"]="0:0:755"
file_permissions["/usr/local/bin/cursoros-display"]="0:0:755"
PERMS

mkdir -p "$here/out"
mkarchiso -v -w "$tmp/work" -o "$here/out" "$profile"
echo "Gotowe: $here/out"
