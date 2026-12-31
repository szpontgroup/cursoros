"""Kaczka na ekranie instalacji. Tempo biegu zależy od obciążenia CPU."""
from gi.repository import GLib, Gtk

import pixelart

SCALE = 4
FRAME_MS = 33


def read_cpu():
    """Zwraca (czas bezczynny, czas całkowity) ze /proc/stat."""
    with open("/proc/stat") as f:
        fields = [int(v) for v in f.readline().split()[1:9]]
    return fields[3] + fields[4], sum(fields)


class DuckTrack(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.progress = 0.0
        self.cpu = self.smooth = 0.0
        self.phase = self.ground = 0.0
        self.running = True
        self.timer = 0
        self.ticks = 0
        self.last = self.sample()

        self.area = Gtk.DrawingArea(content_height=92, hexpand=True)
        self.area.set_draw_func(self.draw)
        self.info = Gtk.Label(label="CPU …", xalign=1)
        self.info.add_css_class("cpu")
        self.append(self.area)
        self.append(self.info)
        self.connect("map", self.start)
        self.connect("unmap", self.pause)

    def sample(self):
        try:
            return read_cpu()
        except (OSError, ValueError, IndexError):
            return 0, 0

    def start(self, *_):
        if self.running and not self.timer:
            self.timer = GLib.timeout_add(FRAME_MS, self.tick)

    def pause(self, *_):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def stop(self):
        self.running = False
        self.pause()
        self.area.queue_draw()

    def tick(self):
        self.ticks += 1
        if self.ticks % 15 == 0:  # pomiar CPU co ok. pół sekundy
            idle, total = self.sample()
            span = total - self.last[1]
            if span > 0:
                self.cpu = max(0.0, min(1.0, 1 - (idle - self.last[0]) / span))
            self.last = (idle, total)
            self.info.set_label(f"CPU {self.cpu:.0%}")
        self.smooth += (self.cpu - self.smooth) * 0.08   # płynne przyspieszanie
        dt = FRAME_MS / 1000
        self.phase = (self.phase + dt * (4 + 20 * self.smooth)) % 4      # klatki nóg na sekundę
        self.ground = (self.ground + dt * (30 + 330 * self.smooth)) % 48  # piksele na sekundę
        self.area.queue_draw()
        return GLib.SOURCE_CONTINUE

    def draw(self, _area, cr, width, height):
        art = pixelart.DUCK_FRAMES[int(self.phase) if self.running else 2]
        columns, lines = pixelart.size(art)
        floor = height - 8
        # ziemia przesuwa się pod kaczką
        cr.set_source_rgb(0.22, 0.22, 0.24)
        cr.rectangle(0, floor, width, SCALE)
        cr.fill()
        x = -self.ground
        while x < width:
            cr.rectangle(x, floor + SCALE, SCALE * 3, SCALE)
            x += 48
        cr.fill()
        # pozycja kaczki = postęp instalacji
        duck_x = int(self.progress * max(0, width - columns * SCALE))
        bob = SCALE if self.running and int(self.phase) % 2 else 0
        pixelart.draw(cr, art, duck_x, floor - lines * SCALE + bob, SCALE)
        # kurz, gdy biegnie szybko
        if self.running and self.smooth > 0.35:
            cr.set_source_rgb(0.4, 0.4, 0.42)
            for n in range(1 + int(self.smooth * 4)):
                offset = (self.ground * 1.5 + n * 17) % 48
                cr.rectangle(duck_x - offset, floor - SCALE * (1 + n % 3), SCALE, SCALE)
            cr.fill()
