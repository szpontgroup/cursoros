# CursorOS

Czarny, minimalistyczny system na bazie Arch Linux: Hyprland + Noctalia, live ISO i graficzny instalator.

## 1. Zbuduj ISO (wybierz jeden sposób)

**Masz Archa** (ok. 15 GB wolnego miejsca):

    sudo pacman -S --needed archiso
    cd system
    sudo ./build.sh

**Masz Dockera na Linuksie** (w folderze projektu):

    docker run --rm --privileged -v "$PWD":/work archlinux bash -c "pacman -Syu --noconfirm archiso && bash /work/build.sh"

**Masz tylko Windowsa:** GitHub zbuduje ISO sam. Workflow jest w `.github/workflows/build-iso.yml`
(uruchamia się po pushu na `main` albo ręcznie).

Zakładka *Actions* → *Build CursorOS ISO* → po zakończeniu pobierz `cursoros-iso`.

Gotowy obraz z dwóch pierwszych sposobów leży w `out/`.

## 2. Przetestuj w maszynie wirtualnej

QEMU:

    qemu-img create -f qcow2 disk.qcow2 40G
    qemu-system-x86_64 -enable-kvm -m 4G -smp 4 -device virtio-vga-gl -display gtk,gl=on \
      -drive file=disk.qcow2,if=virtio -cdrom out/cursoros-*.iso -boot d

VirtualBox / VMware: włącz akcelerację 3D, inaczej Hyprland może dać czarny ekran.

Na pendrive: Rufus (tryb DD), balenaEtcher albo Ventoy. **Wyłącz Secure Boot.**

## 3. Instalacja

Live startuje od razu do pulpitu i otwiera instalator. Można go zamknąć i testować system,
a potem wrócić: Super+Spacja → „Zainstaluj CursorOS”.

Kroki: język → klawiatura → strefa czasowa → internet → konto → programy → dysk → wszystko gotowe → instalacja.

- **Internet** – lista sieci Wi-Fi; bez karty Wi-Fi podłącz kabel. Zapisana sieć zostaje po instalacji.
- **Cały dysk** – kasuje wszystko na wybranym dysku, opcjonalnie z osobną partycją `/home`.
- **Partycja** – formatuje wybraną partycję (ext4). Możesz wskazać osobną `/home`; domyślnie
  **nie** jest formatowana. W UEFI potrzebna jest istniejąca partycja EFI, w BIOS z GPT
  partycja „BIOS boot” 1 MiB.
- **Programy** – lista do zaznaczenia i pola na własne pakiety Arch oraz ID Flatpak.
  Flatpak i Flathub instalują się zawsze.

Przed instalacją na prawdziwym komputerze zrób kopię danych.
Log instalacji: `/var/log/cursoros-install.log`.

## Wygląd

Catppuccin Mocha (mauve) na czarnym tle: Noctalia, ekran logowania, kitty, ramki okien,
aplikacje GTK i instalator. Ekran ładowania (Plymouth) działa przy starcie z USB i po instalacji.
Grafikę generuje `python3 tools/make_art.py` (wymaga python-pillow).

## Ekran i maszyny wirtualne

`cursoros-display` przy starcie ustawia ekran: na prawdziwym komputerze zostaje rozdzielczość
natywna monitora (np. 1920×1080), w VM wybierane jest 1920×1080 (albo najbliższy mniejszy tryb).
Do 1920×1200 nie ma powiększenia. Instalator sam zwęża się na małym ekranie.

## Skróty

| Skrót | Działanie |
|---|---|
| Super+Spacja | launcher |
| Super+Enter / B / E | kitty / Firefox / pliki |
| Super+A | centrum sterowania (Wi-Fi, dźwięk) |
| Super+, | ustawienia Noctalii |
| Super+Q / F / V | zamknij / pełny ekran / pływające |
| Super+1–0 (z Shift: przenieś okno) | obszary robocze |
| Super+L | zablokuj |
| Print | zrzut ekranu |

## Co gdzie zmieniać

| Plik | Co |
|---|---|
| `airootfs/etc/skel/.config/hypr/hyprland.lua` | okna, animacje, skróty |
| `airootfs/etc/skel/.config/noctalia/config.toml` | pasek, dock, kolory |
| `airootfs/usr/share/cursoros/target-packages.txt` | pakiety instalowane na dysk |
| `packages.x86_64` | pakiety w live ISO |
| `airootfs/usr/local/lib/cursoros/` | instalator (lista programów: `CATALOG` w `installer.py`) |

Okno instalatora można obejrzeć bez zmian na dysku:
`CURSOROS_DEMO=1 python3 airootfs/usr/local/lib/cursoros/installer.py`

## Karty NVIDIA

Instalator sam wykrywa kartę:

- **RTX i GTX 16xx (Turing i nowsze):** instaluje `nvidia-open`, `nvidia-utils`, `egl-wayland`
  i `libva-nvidia-driver`. Opcję można odznaczyć na ekranie „Programy”.
- **GTX 10xx i starsze:** `nvidia-open` ich nie obsługuje, zostaje nouveau.
- **Laptop z Intel/AMD + NVIDIA:** sterownik się instaluje, ale obraz dalej daje układ Intel/AMD.

Live ISO też używa `nvidia-open`; na starszych kartach samo przełącza się na nouveau.
Nie testowałem tego
na prawdziwej karcie NVIDIA. Przy czarnym ekranie po instalacji przejdź na konsolę (Ctrl+Alt+F3),
usuń pakiety: `sudo pacman -Rns nvidia-open nvidia-utils libva-nvidia-driver`, w
`/etc/mkinitcpio.conf` wyczyść `nvidia*` z `MODULES` i dodaj `kms` do `HOOKS`, potem
`sudo rm /etc/cursoros-nvidia && sudo mkinitcpio -P` i restart.

Ograniczenia: brak szyfrowania dysku, system plików ext4. Interfejs instalatora jest po polsku lub angielsku.
