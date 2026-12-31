"""Graficzny instalator CursorOS (GTK4 + libadwaita).

CURSOROS_DEMO=1 uruchamia okno na przykładowych dyskach, bez żadnych zmian.
"""
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import disks  # noqa: E402
import gpu  # noqa: E402
import network  # noqa: E402
import pixelart  # noqa: E402
from duck import DuckTrack  # noqa: E402

ART = Path(__file__).resolve().parent / "art"
DEMO = os.environ.get("CURSOROS_DEMO") == "1"
UEFI = DEMO or Path("/sys/firmware/efi").is_dir()

LANGUAGES = [("Polski", "pl_PL", "pl"), ("English (US)", "en_US", "us"), ("English (UK)", "en_GB", "gb"),
             ("Deutsch", "de_DE", "de"), ("Français", "fr_FR", "fr"), ("Español", "es_ES", "es"),
             ("Italiano", "it_IT", "it"), ("Čeština", "cs_CZ", "cz"), ("Українська", "uk_UA", "ua"),
             ("Português", "pt_PT", "pt")]
KEYBOARDS = [("Polski (programisty)", "pl"), ("US", "us"), ("UK", "gb"), ("Deutsch", "de"),
             ("Français", "fr"), ("Español", "es"), ("Italiano", "it"), ("Čeština", "cz"),
             ("Українська", "ua"), ("Português", "pt")]

# (nazwa, opis pl, opis en, źródło, identyfikator)
CATALOG = [
    ("Discord", "czat", "chat", "pacman", "discord"),
    ("Telegram", "czat", "chat", "pacman", "telegram-desktop"),
    ("Thunderbird", "poczta", "e-mail", "pacman", "thunderbird"),
    ("Spotify", "muzyka", "music", "flatpak", "com.spotify.Client"),
    ("Steam", "gry", "games", "flatpak", "com.valvesoftware.Steam"),
    ("Heroic", "gry Epic i GOG", "Epic and GOG games", "flatpak", "com.heroicgameslauncher.hgl"),
    ("Prism Launcher", "Minecraft", "Minecraft", "pacman", "prismlauncher"),
    ("RetroArch", "emulator retro", "retro emulator", "pacman", "retroarch"),
    ("VLC", "odtwarzacz", "media player", "pacman", "vlc vlc-plugins-all"),
    ("OBS Studio", "nagrywanie i streaming", "recording and streaming", "pacman", "obs-studio"),
    ("GIMP", "grafika", "image editor", "pacman", "gimp"),
    ("Krita", "rysowanie", "painting", "pacman", "krita"),
    ("Blender", "3D", "3D", "pacman", "blender"),
    ("Kdenlive", "montaż wideo", "video editor", "pacman", "kdenlive"),
    ("Audacity", "dźwięk", "audio editor", "pacman", "audacity"),
    ("LibreOffice", "biuro", "office", "pacman", "libreoffice-fresh"),
    ("Code - OSS", "edytor kodu", "code editor", "pacman", "code"),
]

# (polski, english)
TEXT = {
    "s_language": ("Język", "Language"), "s_keyboard": ("Klawiatura", "Keyboard"),
    "s_time": ("Czas", "Time"), "s_account": ("Konto", "Account"), "s_disk": ("Dysk", "Disk"),
    "s_network": ("Internet", "Internet"), "s_packages": ("Programy", "Apps"),
    "h_network": ("Internet", "Internet"),
    "d_network": ("Potrzebny do pobrania systemu.", "Needed to download the system."),
    "scanning": ("Szukam sieci…", "Looking for networks…"),
    "online": ("Połączono z internetem", "Connected to the internet"),
    "offline": ("Brak internetu", "No internet"),
    "no_wifi": ("Nie ma karty Wi-Fi. Podłącz kabel Ethernet i kliknij „Odśwież listę”.",
                "No Wi-Fi adapter. Plug in an Ethernet cable and click Refresh."),
    "cable": ("Kabel Ethernet podłączony", "Ethernet cable connected"),
    "connect": ("Połącz", "Connect"), "connecting": ("Łączę…", "Connecting…"),
    "wifi_pass": ("Hasło do sieci", "Network password"),
    "e_net": ("Najpierw połącz się z internetem.", "Connect to the internet first."),
    "h_packages": ("Co jeszcze zainstalować?", "Anything else to install?"),
    "d_packages": ("Flatpak i Flathub instalują się zawsze.", "Flatpak and Flathub are always installed."),
    "nv_open": ("Sterownik NVIDIA (nvidia-open)", "NVIDIA driver (nvidia-open)"),
    "nv_old": ("Twoja karta NVIDIA jest za stara dla nvidia-open (potrzeba GTX 16xx lub RTX). Zostaje nouveau.",
               "Your NVIDIA card is too old for nvidia-open (needs GTX 16xx or RTX). Keeping nouveau."),
    "own_pac": ("Własne pakiety Arch (po spacji)", "Extra Arch packages (space separated)"),
    "own_flat": ("Własne ID Flatpak, np. org.videolan.VLC", "Extra Flatpak IDs, e.g. org.videolan.VLC"),
    "e_pkg": ("Niepoprawna nazwa pakietu lub ID Flatpak.", "Invalid package name or Flatpak ID."),
    "sep_home": ("Osobna partycja /home na Twoje pliki", "Separate /home partition for your files"),
    "root_size": ("Rozmiar partycji systemowej (GiB)", "System partition size (GiB)"),
    "home_part": ("Partycja /home", "/home partition"), "no_home": ("Bez osobnej", "None"),
    "format_home": ("Sformatuj /home (usunie pliki!)", "Format /home (erases files!)"),
    "e_home": ("/home musi być inną partycją; bez formatowania tylko ext4, btrfs lub xfs.",
               "/home must be another partition; without formatting only ext4, btrfs or xfs."),
    "e_space": ("Dysk jest za mały na taki rozmiar i /home.", "Disk too small for this size plus /home."),
    "none": ("Nic dodatkowego", "Nothing extra"),
    "splash": ("Ustawiam ekran ładowania…", "Setting up the boot screen…"),
    "flatpak": ("Instaluję Flatpaki…", "Installing Flatpaks…"),
    "warn": ("Nie udało się zainstalować: ", "Could not install: "),
    "s_summary": ("Podsumowanie", "Summary"), "s_install": ("Instalacja", "Install"),
    "h_language": ("Witaj w CursorOS", "Welcome to CursorOS"),
    "d_language": ("Wybierz język systemu. Możesz zamknąć to okno i najpierw przetestować system.",
                   "Choose the system language. You can close this window and try the system first."),
    "language": ("Język systemu", "System language"),
    "h_keyboard": ("Układ klawiatury", "Keyboard layout"),
    "d_keyboard": ("Układ działa od razu, więc możesz go sprawdzić.", "Applied right away, so you can test it."),
    "layout": ("Układ", "Layout"), "test": ("Pole testowe", "Type here to test"),
    "h_time": ("Strefa czasowa", "Time zone"),
    "d_time": ("Godzina synchronizuje się z internetem.", "The clock syncs over the internet."),
    "zone": ("Strefa", "Zone"),
    "h_account": ("Twoje konto", "Your account"),
    "d_account": ("To konto będzie miało uprawnienia administratora (sudo).",
                  "This account gets administrator rights (sudo)."),
    "user": ("Nazwa użytkownika", "Username"), "host": ("Nazwa komputera", "Computer name"),
    "pass": ("Hasło", "Password"), "pass2": ("Powtórz hasło", "Repeat password"),
    "e_user": ("Nazwa: małe litery, cyfry, - lub _, zaczyna się literą.",
               "Username: lowercase letters, digits, - or _, starting with a letter."),
    "e_host": ("Nazwa komputera: litery, cyfry i myślniki.", "Computer name: letters, digits, hyphens."),
    "e_pass": ("Wpisz to samo hasło dwa razy (min. 4 znaki).", "Enter the same password twice (min. 4)."),
    "h_disk": ("Gdzie zainstalować?", "Where to install?"),
    "d_disk": ("Potrzeba minimum 20 GiB i internetu.", "At least 20 GiB and internet are required."),
    "mode_disk": ("Cały dysk (wszystko na nim zostanie usunięte)", "Whole disk (everything on it is erased)"),
    "mode_part": ("Istniejąca partycja (zostanie sformatowana)", "Existing partition (will be formatted)"),
    "disk": ("Dysk", "Disk"), "part": ("Partycja systemowa", "System partition"),
    "esp": ("Partycja EFI (bez formatowania)", "EFI partition (not formatted)"),
    "refresh": ("Odśwież listę", "Refresh list"), "network": ("Ustawienia sieci", "Network settings"),
    "e_disk": ("Wybierz dysk lub partycję (min. 20 GiB).", "Pick a disk or partition (min. 20 GiB)."),
    "e_esp": ("Brak partycji EFI. Wybierz cały dysk albo ją utwórz.",
              "No EFI partition. Use a whole disk or create one."),
    "h_summary": ("Wszystko gotowe", "Ready to install"),
    "d_summary": ("Sprawdź uważnie. Tego kroku nie da się cofnąć.", "Check carefully. This cannot be undone."),
    "confirm": ("Rozumiem, że dane na {} zostaną usunięte", "I understand that data on {} will be erased"),
    "h_install": ("Instaluję CursorOS", "Installing CursorOS"),
    "d_install": ("Nie wyłączaj komputera.", "Do not turn off the computer."),
    "details": ("Szczegóły", "Details"),
    "network_step": ("Sprawdzam połączenie i pakiety…", "Checking connection and packages…"),
    "partition": ("Przygotowuję dysk…", "Preparing the disk…"), "format": ("Formatuję…", "Formatting…"),
    "packages": ("Pobieram i instaluję pakiety…", "Downloading and installing packages…"),
    "configure": ("Konfiguruję system…", "Configuring the system…"),
    "desktop": ("Układam pulpit…", "Setting up the desktop…"), "user_step": ("Tworzę konto…", "Creating your account…"),
    "services": ("Włączam usługi…", "Enabling services…"), "bootloader": ("Instaluję bootloader…", "Installing the bootloader…"),
    "finish": ("Kończę…", "Finishing…"),
    "done": ("Gotowe! Wyjmij pendrive i uruchom ponownie.", "Done! Remove the USB stick and restart."),
    "failed": ("Instalacja nieudana", "Installation failed"),
    "back": ("Wstecz", "Back"), "next": ("Dalej", "Next"), "install": ("Zainstaluj", "Install"),
    "reboot": ("Uruchom ponownie", "Restart"),
}
STEPS = ["language", "keyboard", "time", "network", "account", "packages", "disk", "summary", "install"]

CSS = b"""
@define-color accent_bg_color #cba6f7;
@define-color accent_fg_color #11111b;
@define-color accent_color #cba6f7;
window, .view { background-color: #000000; color: #cdd6f4; }
headerbar { background-color: #000000; box-shadow: none; }
.sidebar { background-color: #11111b; border-right: 1px solid #313244; padding: 24px 16px; }
.brand { font-size: 20px; font-weight: 800; }
.cpu { color: #6c7086; font-family: monospace; }
.step { padding: 7px 12px; border-radius: 10px; color: #6c7086; }
.step.current { background-color: #313244; color: #cba6f7; font-weight: 700; }
.step.past { color: #a6adc8; }
.page-title { font-size: 30px; font-weight: 800; }
window.tight .page-title { font-size: 21px; }
window.tight .step { padding: 3px 10px; }
window.tight .sidebar { padding: 12px 10px; }
window.tight row { min-height: 40px; }
.page-desc { color: #a6adc8; }
.error { color: #f38ba8; }
.good { color: #a6e3a1; font-weight: 700; }
list.boxed-list { background-color: #181825; border: 1px solid #313244; box-shadow: none; }
button { border-radius: 10px; }
button.suggested-action { background-color: #cba6f7; color: #11111b; font-weight: 700; }
button.suggested-action:disabled { background-color: #313244; color: #6c7086; }
progressbar trough, progressbar progress { min-height: 8px; border-radius: 8px; }
progressbar progress { background-color: #cba6f7; }
textview, textview text { background-color: #11111b; color: #a6adc8; }
checkbutton check:checked { background-color: #cba6f7; color: #11111b; }
"""


def timezones():
    try:
        lines = Path("/usr/share/zoneinfo/zone1970.tab").read_text().splitlines()
        return sorted({l.split("\t")[2] for l in lines if l and not l.startswith("#")} | {"UTC"})
    except OSError:
        return ["Europe/Warsaw", "UTC"]


def demo_tree():
    gib = 1024**3
    return [{"path": "/dev/nvme0n1", "type": "disk", "size": 476 * gib, "model": "Demo SSD", "pttype": "gpt",
             "children": [
                 {"path": "/dev/nvme0n1p1", "type": "part", "size": gib, "fstype": "vfat",
                  "parttype": disks.ESP_GUID},
                 {"path": "/dev/nvme0n1p2", "type": "part", "size": 200 * gib, "fstype": "ntfs"},
                 {"path": "/dev/nvme0n1p3", "type": "part", "size": 274 * gib, "fstype": "ext4"}]}]


class Dropdown(Gtk.DropDown):
    def __init__(self, labels, search=False):
        super().__init__(model=Gtk.StringList.new(labels), valign=Gtk.Align.CENTER)
        if search:
            self.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
            self.set_enable_search(True)


class Installer(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="CursorOS", )
        width, height = self.screen_size()
        self.set_default_size(min(960, width - 20), min(660, height - 120))
        self.layout = None
        self.lang = 0
        self.kb = 0
        self.zones = timezones()
        self.zone = self.zones.index("Europe/Warsaw") if "Europe/Warsaw" in self.zones else 0
        self.values = {"user": "", "host": "cursoros", "pass": "", "pass2": ""}
        self.whole = True
        self.sep_home = False
        self.root_gib = 50
        self.home = 0                 # 0 = bez osobnej partycji
        self.format_home = False
        self.net = None
        self.net_busy = False
        self.net_error = ""
        self.wifi_pass = ""
        self.picked = set()
        self.gpu = ("open", False) if DEMO else gpu.detect()
        self.nvidia = self.gpu[0] == "open"
        self.own = {"own_pac": "", "own_flat": ""}
        self.target = self.esp = 0
        self.page = 0
        self.busy = False
        self.finished = False
        self.tree = []
        self.scan()
        self.connect("close-request", lambda *_: self.busy)  # nie zamykaj w trakcie
        self.render()
        GLib.timeout_add(250, self.fit)   # okno bywa zmieniane przez kompozytor

    def screen_size(self):
        monitors = Gdk.Display.get_default().get_monitors()
        if monitors.get_n_items() == 0:
            return 1024, 768
        area = monitors.get_item(0).get_geometry()
        return area.width, area.height

    def fit(self, force=False):
        """Dopasowuje układ do aktualnego rozmiaru okna."""
        width = self.get_width() or self.get_default_size()[0]
        height = self.get_height() or self.get_default_size()[1]
        layout = (width < 760, width < 900 or height < 620)   # (wąsko, ciasno)
        if layout == self.layout and not force:
            return GLib.SOURCE_CONTINUE
        self.layout = narrow, tight = layout
        self.side_scroll.set_visible(not narrow)
        self.step_label.set_visible(narrow)
        if self.art:
            self.art.set_visible(not narrow)
        side = 20 if tight else 44
        for edge in ("start", "end"):
            getattr(self.body, f"set_margin_{edge}")(side)
        self.nav.set_margin_end(side)
        self.nav.set_margin_bottom(12 if tight else 28)
        (self.add_css_class if tight else self.remove_css_class)("tight")
        return GLib.SOURCE_CONTINUE

    def t(self, key):
        return TEXT[key][0 if LANGUAGES[self.lang][1] == "pl_PL" else 1]

    def scan(self):
        try:
            self.tree = demo_tree() if DEMO else disks.scan()
        except (OSError, subprocess.CalledProcessError):
            self.tree = []
        allowed = disks.target_disks(self.tree)
        self.disks = [d for d in allowed if d["size"] >= disks.MIN_BYTES]
        parts = [p for d in allowed for p in disks.partitions(d)]
        self.esps = [p for p in parts if disks.is_esp(p)]
        free = [p for p in parts if not disks.is_esp(p) and not disks.mounts(p)
                and (p.get("parttype") or "").lower() != disks.BIOS_BOOT_GUID]
        self.parts = [p for p in free if p["size"] >= disks.MIN_BYTES]
        self.homes = [p for p in free if p["size"] >= 5 * 1024**3]

    # --- szkielet okna -------------------------------------------------
    def render(self):
        root = Gtk.Box()
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, width_request=190)
        side.add_css_class("sidebar")
        brand = Gtk.Box(spacing=10, margin_start=12, margin_bottom=24)
        brand.append(self.picture("logo", 2))
        brand.append(self.label("CursorOS", "brand"))
        side.append(brand)
        for i, name in enumerate(STEPS):
            item = self.label(self.t("s_" + name), "step")
            if i == self.page:
                item.add_css_class("current")
            elif i < self.page:
                item.add_css_class("past")
            side.append(item)
        self.side_scroll = Gtk.ScrolledWindow(child=side, hscrollbar_policy=Gtk.PolicyType.NEVER,
                                              propagate_natural_width=True)
        root.append(self.side_scroll)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        header = Adw.HeaderBar(show_title=False)
        self.step_label = self.label("", "page-desc")
        self.step_label.set_wrap(False)
        header.pack_start(self.step_label)
        main.append(header)
        name = STEPS[self.page]
        self.step_label.set_label(f"{self.page + 1}/{len(STEPS)} · {self.t('s_' + name)}")
        self.art = None
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                       margin_start=44, margin_end=44, margin_bottom=16)
        head = Gtk.Box(spacing=20)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, hexpand=True,
                        valign=Gtk.Align.CENTER)
        words.append(self.label(self.t("h_" + name), "page-title"))
        words.append(self.label(self.t("d_" + name), "page-desc"))
        head.append(words)
        if name != "install":
            self.art = self.picture(name, 3)
            head.append(self.art)
        body.append(head)
        self.error = self.label("", "error")
        getattr(self, "page_" + name)(body)
        body.append(self.error)
        main.append(Gtk.ScrolledWindow(child=body, vexpand=True, hscrollbar_policy=Gtk.PolicyType.AUTOMATIC))

        nav = Gtk.Box(spacing=10, halign=Gtk.Align.END, margin_end=44, margin_bottom=28)
        if name != "install":
            if self.page:
                nav.append(self.button("back", lambda *_: self.go(-1)))
            self.next = self.button("install" if name == "summary" else "next", self.forward, True)
            self.next.set_sensitive(name != "summary")
            nav.append(self.next)
        else:
            self.reboot = self.button("reboot", self.do_reboot, True)
            self.reboot.set_visible(False)
            nav.append(self.reboot)
            self.retry = self.button("back", lambda *_: self.go(STEPS.index("packages") - self.page))
            self.retry.set_visible(False)
            nav.append(self.retry)
        main.append(nav)
        root.append(main)
        self.set_content(root)
        self.body, self.nav = body, nav
        self.fit(force=True)

    def picture(self, name, scale):
        image = cairo.ImageSurface.create_from_png(str(ART / f"{name}.png"))
        area = Gtk.DrawingArea(content_width=int(image.get_width() * scale),
                               content_height=int(image.get_height() * scale),
                               valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)

        def paint(_area, cr, _w, _h):
            cr.scale(scale, scale)
            cr.set_source_surface(image, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)  # ostre piksele
            cr.paint()
        area.set_draw_func(paint)
        return area

    def label(self, text, css=None):
        lab = Gtk.Label(label=text, xalign=0, wrap=True)
        if css:
            lab.add_css_class(css)
        return lab

    def button(self, key, callback, primary=False):
        btn = Gtk.Button(label=self.t(key))
        btn.connect("clicked", callback)
        if primary:
            btn.add_css_class("suggested-action")
        return btn

    def rows(self, body):
        box = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        box.add_css_class("boxed-list")
        body.append(box)
        return box

    def combo(self, box, title, labels, selected, changed, search=False):
        row = Adw.ActionRow(title=title)
        drop = Dropdown(labels, search)
        drop.set_selected(selected)
        drop.connect("notify::selected", lambda d, _: changed(d.get_selected()))
        row.add_suffix(drop)
        box.append(row)
        return drop

    # --- strony --------------------------------------------------------
    def page_language(self, body):
        def changed(i):
            self.lang = i
            self.kb = [k for _, k in KEYBOARDS].index(LANGUAGES[i][2])
            self.apply_keyboard()
            GLib.idle_add(self.render)
        self.combo(self.rows(body), self.t("language"), [l[0] for l in LANGUAGES], self.lang, changed)

    def page_keyboard(self, body):
        def changed(i):
            self.kb = i
            self.apply_keyboard()
        box = self.rows(body)
        self.combo(box, self.t("layout"), [k[0] for k in KEYBOARDS], self.kb, changed)
        box.append(Adw.EntryRow(title=self.t("test")))

    def apply_keyboard(self):
        if not DEMO:
            layout = KEYBOARDS[self.kb][1]
            subprocess.run(["hyprctl", "eval", f'hl.config({{ input = {{ kb_layout = "{layout}" }} }})'],
                           capture_output=True)

    def page_time(self, body):
        self.combo(self.rows(body), self.t("zone"), self.zones, self.zone,
                   lambda i: setattr(self, "zone", i), search=True)

    def page_account(self, body):
        box = self.rows(body)
        for key in self.values:
            cls = Adw.PasswordEntryRow if key.startswith("pass") else Adw.EntryRow
            row = cls(title=self.t(key))
            row.set_text(self.values[key])
            row.connect("changed", lambda r, k=key: self.values.__setitem__(k, r.get_text()))
            box.append(row)

    def refresh_network(self, job=None):
        """Skanuje (i ewentualnie łączy) w tle, potem odświeża stronę."""
        if self.net_busy:
            return
        self.net_busy = True

        def work():
            error = job() if job else ""
            if DEMO:
                state = {"wifi": True, "cable": False, "online": True, "networks": [
                    {"ssid": "Dom_5G", "signal": 88, "secure": True, "used": True},
                    {"ssid": "Sasiad", "signal": 41, "secure": True, "used": False}]}
            else:
                state = network.status()
            GLib.idle_add(done, state, error)

        def done(state, error):
            self.net, self.net_error, self.net_busy = state, error, False
            if STEPS[self.page] == "network":
                self.render()
        threading.Thread(target=work, daemon=True).start()

    def page_network(self, body):
        if self.net is None or self.net_busy:
            body.append(self.label(self.t("scanning")))
            body.append(Gtk.Spinner(spinning=True, height_request=32))
            if self.net is None:
                self.refresh_network()
            return
        net = self.net
        body.append(self.label(self.t("online" if net["online"] else "offline"),
                               "good" if net["online"] else "error"))
        if net["cable"]:
            body.append(self.label(self.t("cable")))
        if not net["wifi"]:
            body.append(self.label(self.t("no_wifi"), "page-desc"))
        elif net["networks"]:
            box = self.rows(body)
            for item in net["networks"][:8]:
                lock = "  🔒" if item["secure"] else ""
                row = Adw.ActionRow(title=GLib.markup_escape_text(item["ssid"]),
                                    subtitle=f"{item['signal']}%{lock}")
                if item["used"]:
                    row.add_suffix(self.label("✓", "good"))
                else:
                    button = self.button("connect", self.connect_wifi)
                    button.ssid, button.secure = item["ssid"], item["secure"]
                    button.set_valign(Gtk.Align.CENTER)
                    row.add_suffix(button)
                box.append(row)
        if self.net_error:
            body.append(self.label(self.net_error, "error"))
        tools = Gtk.Box(spacing=10)

        def rescan(*_):
            self.refresh_network()
            self.render()
        tools.append(self.button("refresh", rescan))
        tools.append(self.button("network", lambda *_: subprocess.Popen(["nm-connection-editor"])))
        body.append(tools)

    def connect_wifi(self, button):
        ssid = button.ssid

        def go(password):
            if not DEMO:
                self.refresh_network(lambda: network.connect(ssid, password))
                self.render()
        if not button.secure:
            go("")
            return
        dialog = Adw.MessageDialog(transient_for=self, heading=ssid, body=self.t("wifi_pass"))
        entry = Gtk.PasswordEntry(show_peek_icon=True, activates_default=True)
        dialog.set_extra_child(entry)
        dialog.add_response("cancel", self.t("back"))
        dialog.add_response("ok", self.t("connect"))
        dialog.set_default_response("ok")
        dialog.connect("response", lambda _d, r: r == "ok" and go(entry.get_text()))
        dialog.present()

    def page_packages(self, body):
        columns = 1 if (self.get_width() or self.get_default_size()[0]) < 760 else 2
        grid = Gtk.Grid(column_spacing=28, row_spacing=4, column_homogeneous=True)
        for i, (name, pl, en, _source, ident) in enumerate(CATALOG):
            about = pl if LANGUAGES[self.lang][1] == "pl_PL" else en
            check = Gtk.CheckButton(label=f"{name} · {about}", active=ident in self.picked)
            check.connect("toggled", lambda c, k=ident:
                          self.picked.add(k) if c.get_active() else self.picked.discard(k))
            grid.attach(check, i % columns, i // columns, 1, 1)
        if self.gpu[0] == "open":
            check = Gtk.CheckButton(label=self.t("nv_open"), active=self.nvidia)
            check.connect("toggled", lambda c: setattr(self, "nvidia", c.get_active()))
            body.append(check)
        elif self.gpu[0] == "old":
            note = self.label(self.t("nv_old"))
            note.set_wrap(True)
            body.append(note)
        body.append(grid)
        box = self.rows(body)
        for key in self.own:
            row = Adw.EntryRow(title=self.t(key))
            row.set_text(self.own[key])
            row.connect("changed", lambda r, k=key: self.own.__setitem__(k, r.get_text()))
            box.append(row)

    def selection(self):
        """(pakiety pacmana, aplikacje Flatpak) z listy i z pól tekstowych."""
        out = {"pacman": [], "flatpak": []}
        for *_, source, ident in CATALOG:
            if ident in self.picked:
                out[source] += ident.split()
        out["pacman"] += self.own["own_pac"].replace(",", " ").split()
        out["flatpak"] += self.own["own_flat"].replace(",", " ").split()
        return list(dict.fromkeys(out["pacman"])), list(dict.fromkeys(out["flatpak"]))

    def home_part(self):
        if self.whole or not 0 < self.home <= len(self.homes):
            return None
        return self.homes[self.home - 1]

    def check_row(self, body, key, value, attr):
        check = Gtk.CheckButton(label=self.t(key), active=value)

        def toggled(c):
            setattr(self, attr, c.get_active())
            GLib.idle_add(self.render)
        check.connect("toggled", toggled)
        body.append(check)

    def part_label(self, p):
        return f"{p['path']}  ·  {disks.human(p['size'])}  ·  {p.get('fstype') or '—'}"

    def page_disk(self, body):
        first = Gtk.CheckButton(label=self.t("mode_disk"), active=self.whole)
        second = Gtk.CheckButton(label=self.t("mode_part"), active=not self.whole, group=first)

        def toggled(btn):
            if self.whole != first.get_active():
                self.whole, self.target, self.home = first.get_active(), 0, 0
                GLib.idle_add(self.render)
        first.connect("toggled", toggled)
        body.append(first)
        body.append(second)
        box = self.rows(body)
        if self.whole:
            names = [f"{d['path']}  ·  {disks.human(d['size'])}  ·  {(d.get('model') or '').strip()}"
                     for d in self.disks]
            self.combo(box, self.t("disk"), names or ["—"], self.target,
                       lambda i: setattr(self, "target", i))
            self.check_row(body, "sep_home", self.sep_home, "sep_home")
            if self.sep_home:
                size = Adw.ActionRow(title=self.t("root_size"))
                spin = Gtk.SpinButton.new_with_range(25, 2000, 5)
                spin.set_valign(Gtk.Align.CENTER)
                spin.set_value(self.root_gib)
                spin.connect("value-changed", lambda b: setattr(self, "root_gib", b.get_value_as_int()))
                size.add_suffix(spin)
                box.append(size)
        else:
            self.combo(box, self.t("part"), [self.part_label(p) for p in self.parts] or ["—"], self.target,
                       lambda i: setattr(self, "target", i))
            if UEFI:
                self.combo(box, self.t("esp"), [self.part_label(p) for p in self.esps] or ["—"], self.esp,
                           lambda i: setattr(self, "esp", i))

            def pick_home(i):
                self.home, self.format_home = i, False
                GLib.idle_add(self.render)
            self.combo(box, self.t("home_part"),
                       [self.t("no_home")] + [self.part_label(p) for p in self.homes], self.home, pick_home)
            if self.home:
                self.check_row(body, "format_home", self.format_home, "format_home")
        tools = Gtk.Box(spacing=10)

        def refresh(*_):
            self.scan()
            self.target = self.esp = self.home = 0
            self.format_home = False
            self.render()
        tools.append(self.button("refresh", refresh))
        body.append(tools)

    def chosen(self):
        items = self.disks if self.whole else self.parts
        return items[self.target] if self.target < len(items) else None

    def page_summary(self, body):
        box = self.rows(body)
        target = self.chosen()["path"]
        items = [("s_language", LANGUAGES[self.lang][0]), ("s_keyboard", KEYBOARDS[self.kb][0]),
                 ("s_time", self.zones[self.zone]), ("s_account", f"{self.values['user']}@{self.values['host']}"),
                 ("s_disk", f"{target} — {self.t('mode_disk' if self.whole else 'mode_part')}")]
        if not self.whole and UEFI:
            items.append(("esp", self.esps[self.esp]["path"]))
        erased = [target]
        home = self.home_part()
        if home:
            items.append(("home_part", home["path"]))
            if self.format_home:
                erased.append(home["path"])
        elif self.whole and self.sep_home:
            items.append(("home_part", f"+  ({self.t('root_size')}: {self.root_gib})"))
        packages, flats = self.selection()
        drivers = ["nvidia-open"] if self.nvidia else []
        items.append(("s_packages", ", ".join(drivers + packages + flats) or self.t("none")))
        for key, value in items:
            row = Adw.ActionRow(title=self.t(key), subtitle=GLib.markup_escape_text(value))
            box.append(row)
        check = Gtk.CheckButton(label=self.t("confirm").format(", ".join(erased)))
        check.connect("toggled", lambda c: self.next.set_sensitive(c.get_active()))
        body.insert_child_after(check, box.get_prev_sibling())

    def page_install(self, body):
        self.status = self.label(self.t("network_step"))
        self.bar = Gtk.ProgressBar(show_text=True)
        self.log = Gtk.TextView(editable=False, monospace=True, cursor_visible=False,
                                wrap_mode=Gtk.WrapMode.CHAR)
        scroll = Gtk.ScrolledWindow(child=self.log, min_content_height=110)
        details = Gtk.Expander(label=self.t("details"), child=scroll)
        self.duck = DuckTrack()
        body.append(self.status)
        body.append(self.duck)
        body.append(self.bar)
        body.append(details)
        self.warnings = []

    # --- nawigacja -----------------------------------------------------
    def problem(self):
        name = STEPS[self.page]
        v = self.values
        if name == "account":
            if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", v["user"]) or v["user"] in ("root", "live", "greeter"):
                return "e_user"
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", v["host"]):
                return "e_host"
            if len(v["pass"]) < 4 or v["pass"] != v["pass2"]:
                return "e_pass"
        if name == "network" and not (self.net and self.net["online"] and not self.net_busy):
            return "e_net"
        if name == "packages":
            packages, flats = self.selection()
            if not all(re.fullmatch(r"[a-z0-9@_+][a-z0-9@._+-]*", p) for p in packages) or not all(
                    re.fullmatch(r"[A-Za-z_][\w-]*(\.[\w-]+){2,}", f) for f in flats):
                return "e_pkg"
        if name == "disk":
            if self.chosen() is None:
                return "e_disk"
            if not self.whole and UEFI and not self.esps:
                return "e_esp"
            if self.whole and self.sep_home and self.chosen()["size"] < (self.root_gib + 12) * 1024**3:
                return "e_space"
            home = self.home_part()
            if home and (home["path"] == self.chosen()["path"] or
                         not self.format_home and home.get("fstype") not in ("ext4", "btrfs", "xfs")):
                return "e_home"
        return None

    def forward(self, *_):
        key = self.problem()
        if key:
            self.error.set_label(self.t(key))
            return
        self.go(1)
        if STEPS[self.page] == "install":
            self.start()

    def go(self, delta):
        self.page += delta
        self.render()

    # --- instalacja ----------------------------------------------------
    def config(self):
        cfg = {"locale": LANGUAGES[self.lang][1], "keyboard": KEYBOARDS[self.kb][1],
               "timezone": self.zones[self.zone], "username": self.values["user"],
               "password": self.values["pass"], "hostname": self.values["host"],
               "mode": "disk" if self.whole else "partition"}
        cfg["disk" if self.whole else "partition"] = self.chosen()["path"]
        if not self.whole and UEFI:
            cfg["esp"] = self.esps[self.esp]["path"]
        if self.whole and self.sep_home:
            cfg["root_gib"] = self.root_gib
        if self.home_part():
            cfg["home"], cfg["format_home"] = self.home_part()["path"], self.format_home
        cfg["packages"], cfg["flatpaks"] = self.selection()
        cfg["nvidia"] = self.nvidia
        return cfg

    def start(self):
        self.busy = True
        threading.Thread(target=self.worker, args=(json.dumps(self.config()),), daemon=True).start()

    def worker(self, payload):
        if DEMO:
            fake = ("import time\nfor p in range(1, 101):\n"
                    " print(f'@@STEP {p} packages', flush=True); print(f'demo: {p}', flush=True)\n"
                    " end = time.time() + .3\n"
                    " while time.time() < end - (.3 if p < 50 else 0): pass\n"
                    " time.sleep(.3 if p < 50 else 0)")
            cmd = [sys.executable, "-c", fake]
        else:
            cmd = ["sudo", "-n", "/usr/local/bin/cursoros-install-backend"]
        ok, message = False, ""
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, errors="replace")
            proc.stdin.write(payload)
            proc.stdin.close()
            for line in proc.stdout:
                line = line.rstrip()
                if line == "@@DONE":
                    ok = True
                elif line.startswith("@@ERROR "):
                    message = line[8:]
                GLib.idle_add(self.on_line, line)
            proc.wait()
        except OSError as exc:
            message = str(exc)
        if not DEMO:
            GLib.idle_add(self.on_end, ok, message)

    def on_line(self, line):
        if line.startswith("@@STEP "):
            _, percent, key = line.split()
            self.bar.set_fraction(int(percent) / 100)
            self.duck.progress = int(percent) / 100
            key = {"network": "network_step", "user": "user_step"}.get(key, key)
            self.status.set_label(self.t(key))
        elif line.startswith("@@WARN "):
            self.warnings.append(line[7:])
        elif not line.startswith("@@"):
            buf = self.log.get_buffer()
            buf.insert(buf.get_end_iter(), line + "\n")
            if buf.get_line_count() > 2000:
                buf.delete(buf.get_start_iter(), buf.get_iter_at_line(500)[1])
            self.log.scroll_to_mark(buf.create_mark(None, buf.get_end_iter(), False), 0, False, 0, 1)

    def on_end(self, ok, message):
        self.busy = False
        self.finished = ok
        self.duck.stop()
        if ok:
            self.values["pass"] = self.values["pass2"] = ""
            self.status.set_label(self.t("done"))
            self.reboot.set_visible(True)
            if self.warnings:
                self.error.set_label(self.t("warn") + ", ".join(self.warnings))
        else:
            self.status.set_label(self.t("failed"))
            self.retry.set_visible(True)
            self.error.set_label(message or "/var/log/cursoros-install.log")

    def do_reboot(self, *_):
        subprocess.run(["systemctl", "reboot"])


def main():
    app = Adw.Application(application_id="os.cursoros.Installer")

    def activate(app):
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        (app.get_active_window() or Installer(app)).present()

    app.connect("activate", activate)
    app.run(None)


if __name__ == "__main__":
    main()
