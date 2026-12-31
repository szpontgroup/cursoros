#!/usr/bin/env python3
"""Generuje grafikę CursorOS w kolorach Catppuccin Mocha (python-pillow).  python3 tools/make_art.py"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent / "airootfs"
ART = ROOT / "usr/local/lib/cursoros/art"
SHARE = ROOT / "usr/share/cursoros"
PLY = ROOT / "usr/share/plymouth/themes/cursoros"

TEXT, SUB, OVERLAY, SURFACE, CRUST = "#cdd6f4", "#a6adc8", "#6c7086", "#313244", "#11111b"
MAUVE, LAVENDER, BLUE, SAPPHIRE, SKY = "#cba6f7", "#b4befe", "#89b4fa", "#74c7ec", "#89dceb"
GREEN, YELLOW, PEACH, PINK, WHITE = "#a6e3a1", "#f9e2af", "#fab387", "#f5c2e7", "#ffffff"


def canvas(n=32):
    im = Image.new("RGBA", (n, n))
    return im, ImageDraw.Draw(im)


# pierwsze (i właściwe) logo CursorOS: biały kursor z szarym cieniem
CURSOR = """
W.............
WW............
WLW...........
WLLWD.........
WLLLWD........
WLLLLWD.......
WLLLLLWD......
WLLLLLLWD.....
WLLLLLLLWD....
WLLLLLLLLWD...
WLLLLLWWWWWD..
WLLWLLWDDDDDD.
WLWDWLLWD.....
WWDDWLLWD.....
WD...WLLWD....
.....WLLWD....
......WWDD....
.......DD.....
"""


def logo():
    im, d = canvas(20)
    colours = {"W": WHITE, "L": "#bfbfc7", "D": "#333338"}
    for y, row in enumerate(CURSOR.strip().split("\n")):
        for x, char in enumerate(row):
            if char in colours:
                d.point((x + 3, y + 1), fill=colours[char])
    return im


def globe():
    im, d = canvas()
    d.ellipse([3, 3, 28, 28], fill=BLUE)
    for poly in ([(7, 8), (13, 5), (16, 9), (12, 12), (13, 15), (8, 16), (5, 13)],
                 [(14, 17), (19, 18), (18, 23), (15, 26), (13, 21)],
                 [(19, 7), (25, 9), (26, 15), (22, 17), (18, 13), (21, 11)]):
        d.polygon(poly, fill=GREEN)
    d.arc([3, 3, 28, 28], 300, 120, fill=SAPPHIRE, width=2)
    d.arc([6, 6, 25, 25], 180, 260, fill=TEXT)
    return im


def keyboard():
    im, d = canvas()
    d.rectangle([1, 10, 30, 25], fill=OVERLAY)
    d.rectangle([2, 8, 29, 23], fill=SURFACE)
    for row, y in enumerate((10, 14)):
        for x in range(4 + row, 26, 4):
            d.rectangle([x, y, x + 2, y + 2], fill=LAVENDER)
            d.line([x, y, x + 2, y], fill=TEXT)
    d.rectangle([9, 19, 22, 20], fill=MAUVE)
    return im


def clock():
    im, d = canvas()
    d.ellipse([3, 3, 28, 28], fill=MAUVE)
    d.ellipse([5, 5, 26, 26], fill=CRUST)
    for i in range(12):
        a = math.radians(i * 30)
        d.point((round(15.5 + 9 * math.cos(a)), round(15.5 + 9 * math.sin(a))), fill=SUB)
    d.rectangle([15, 8, 16, 16], fill=TEXT)
    d.rectangle([15, 15, 22, 16], fill=PEACH)
    return im


def wifi():
    im, d = canvas()
    for r, colour in ((14, MAUVE), (9, BLUE), (4, SKY)):
        d.arc([15 - r, 24 - r, 16 + r, 25 + r], 225, 315, fill=colour, width=3)
    d.rectangle([14, 23, 17, 26], fill=TEXT)
    return im


def user():
    im, d = canvas()
    d.ellipse([9, 3, 22, 17], fill=PEACH)
    d.pieslice([9, 3, 22, 17], 180, 360, fill=SURFACE)
    d.point([(13, 11), (18, 11)], fill=CRUST)
    d.pieslice([3, 19, 28, 45], 180, 360, fill=MAUVE)
    d.polygon([(12, 19), (19, 19), (15, 23)], fill=TEXT)
    return im


def disk():
    im, d = canvas()
    d.rectangle([3, 8, 28, 24], fill=SUB)
    d.rectangle([3, 19, 28, 24], fill=OVERLAY)
    d.line([3, 8, 28, 8], fill=TEXT)
    d.rectangle([6, 11, 19, 15], fill=CRUST)
    d.rectangle([7, 12, 13, 14], fill=MAUVE)
    d.rectangle([23, 21, 25, 22], fill=GREEN)
    for x in range(6, 17, 3):
        d.rectangle([x, 21, x + 1, 22], fill=SURFACE)
    return im


def packages():
    im, d = canvas()
    d.polygon([(16, 3), (29, 9), (16, 15), (3, 9)], fill=YELLOW)
    d.polygon([(3, 9), (15, 15), (15, 29), (3, 23)], fill=PEACH)
    d.polygon([(16, 15), (29, 9), (29, 23), (16, 29)], fill="#c98a67")
    d.polygon([(9, 6), (12, 5), (24, 11), (21, 12)], fill=MAUVE)
    d.polygon([(21, 12), (24, 11), (24, 17), (21, 18)], fill=LAVENDER)
    return im


def check():
    im, d = canvas()
    d.ellipse([3, 3, 28, 28], fill=GREEN)
    d.line([(9, 16), (14, 21), (23, 11)], fill=CRUST, width=4)
    return im


GLYPHS = {
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "u": ".....|.....|#...#|#...#|#...#|#..##|.##.#",
    "r": ".....|.....|#.##.|##..#|#....|#....|#....", "s": ".....|.....|.####|#....|.###.|....#|####.",
    "o": ".....|.....|.###.|#...#|#...#|#...#|.###.", "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
}


def wordmark(word="CursorOS"):
    im = Image.new("RGBA", (len(word) * 6, 8))
    d = ImageDraw.Draw(im)
    for n, char in enumerate(word):
        for y, row in enumerate(GLYPHS[char].split("|")):
            for x, bit in enumerate(row):
                if bit == "#":
                    d.point((n * 6 + x + 1, y + 1), fill="#45475a")
                    d.point((n * 6 + x, y), fill="#c8c8cd")
    return im


def big(im, scale):
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def screen(width, height, scale, path):
    im = Image.new("RGBA", (width, height), "#000000")
    mark, text = big(logo(), scale), big(wordmark(), max(1, scale // 3))
    top = (height - mark.height - text.height - scale * 4) // 2
    im.alpha_composite(mark, ((width - mark.width) // 2, top))
    im.alpha_composite(text, ((width - text.width) // 2, top + mark.height + scale * 4))
    im.convert("RGB").save(path, optimize=True)


def spinner(frame, frames=60):
    """Łuk z miękko gasnącym ogonem (rysowany 4x większy i zmniejszany)."""
    im = Image.new("RGBA", (224, 224))
    d = ImageDraw.Draw(im)
    head = frame * 360 / frames - 90
    for i in range(90):                      # od ogona do czoła
        angle = head - (89 - i) * 3
        alpha = int(255 * (i / 89) ** 1.8)
        d.arc([10, 10, 213, 213], angle, angle + 4, fill=(255, 255, 255, alpha), width=16)
    x = 112 + 94 * math.cos(math.radians(head + 3))
    y = 112 + 94 * math.sin(math.radians(head + 3))
    d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(255, 255, 255, 255))
    return im.resize((56, 56), Image.LANCZOS)


def glow(size=640):
    """Delikatna poświata za logo, z ditheringiem, żeby nie było pasów."""
    alpha = Image.new("L", (size, size))
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    half = size / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - half, y - half) / half
            if r < 1:
                value = 30 * (1 - r) ** 2.2
                alpha.putpixel((x, y), int(value + bayer[y % 4][x % 4] / 16))
    im = Image.new("RGBA", (size, size), (190, 200, 255, 0))
    im.putalpha(alpha)
    return im


def main():
    for folder in (ART, SHARE, PLY, ROOT / "usr/share/backgrounds/cursoros"):
        folder.mkdir(parents=True, exist_ok=True)
    art = dict(logo=logo(), language=globe(), keyboard=keyboard(), time=clock(), network=wifi(),
               account=user(), disk=disk(), packages=packages(), summary=check())
    for name, im in art.items():
        im.save(ART / f"{name}.png")
    big(logo(), 26).save(SHARE / "logo.png")
    screen(2560, 1440, 12, ROOT / "usr/share/backgrounds/cursoros/wallpaper.png")
    screen(640, 480, 8, SHARE / "boot.png")
    big(logo(), 9).save(PLY / "logo.png")
    big(wordmark(), 5).save(PLY / "name.png")
    for i in range(60):
        spinner(i).save(PLY / f"spin-{i}.png")
    glow().save(PLY / "glow.png")
    im = logo()
    rects = ""
    for y in range(20):
        for x in range(20):
            r, g, b, a = im.getpixel((x, y))
            if a:
                rects += f'<rect x="{x}" y="{y}" width="1.02" height="1.02" fill="#{r:02x}{g:02x}{b:02x}"/>'
    (ROOT / "usr/share/icons/hicolor/scalable/apps/cursoros.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" shape-rendering="crispEdges">{rects}</svg>\n')


if __name__ == "__main__":
    main()
