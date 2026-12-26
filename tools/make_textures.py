#!/usr/bin/env python3
"""Draw the plain shapes JellyELEC's screens are built from: fades, pills, rings, masks and icons.

Writes PNGs into the add-on's media folder. Run it again after changing a shape:

    python3 tools/make_textures.py

Everything is white (or white with see-through parts), so the screens colour each shape with
<colordiffuse>. Shapes are drawn four times larger and scaled down, for smooth edges.

Needs Pillow (pip install pillow).
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

MEDIA = Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "media"
SCALE = 4
WHITE = (255, 255, 255, 255)

# The screens' background colour, which the fades blend into.
BACKGROUND = (11, 12, 17)


def save(image, name):
    image.save(MEDIA / name, optimize=True)
    print(f"  {name}  {image.width}x{image.height}")


def smooth(width, height, draw_shape):
    """Draw at SCALE times the size with draw_shape(draw, scale), then scale down."""
    big = Image.new("RGBA", (width * SCALE, height * SCALE), (255, 255, 255, 0))
    draw_shape(ImageDraw.Draw(big), SCALE)
    return big.resize((width, height), Image.LANCZOS)


# Fades ---------------------------------------------------------------------------

def fade(length, stops, horizontal):
    """A strip of the background colour whose opacity follows stops: [(position 0-1, alpha 0-255)]."""
    strip = Image.new("RGBA", (length, 1) if horizontal else (1, length))
    for index in range(length):
        position = index / (length - 1)
        for (start, start_alpha), (end, end_alpha) in zip(stops, stops[1:]):
            if start <= position <= end:
                share = (position - start) / (end - start) if end > start else 0
                alpha = round(start_alpha + (end_alpha - start_alpha) * share)
                break
        strip.putpixel((index, 0) if horizontal else (0, index), (*BACKGROUND, alpha))
    return strip.resize((length, 4) if horizontal else (4, length))


# Shapes --------------------------------------------------------------------------

def rounded_box(size, radius):
    return smooth(size, size, lambda draw, s: draw.rounded_rectangle(
        (0, 0, size * s - 1, size * s - 1), radius=radius * s, fill=WHITE))


def rounded_ring(size, radius, thickness):
    return smooth(size, size, lambda draw, s: draw.rounded_rectangle(
        (0, 0, size * s - 1, size * s - 1), radius=radius * s, outline=WHITE, width=thickness * s))


def library_focus_pill():
    """The focused library: a Jellyfin-blue outline with a faint blue fill, 4px clear above and
    below so it sits inside the 64px-tall bar. Coloured here, as it's used as a button texture."""
    blue = (0, 164, 220)
    def draw_pill(draw, s):
        box = (0, 4 * s, 64 * s - 1, 60 * s - 1)
        draw.rounded_rectangle(box, radius=28 * s, fill=(*blue, 46), outline=(*blue, 255), width=3 * s)
    return smooth(64, 64, draw_pill)


def library_underline():
    """The current library when the bar isn't focused: a bar along the bottom, 22px in from
    each end (stretched with border="22,0,22,0"). White, coloured with colordiffuse."""
    def draw_line(draw, s):
        draw.rounded_rectangle((22 * s, 56 * s, 42 * s - 1, 60 * s - 1), radius=2 * s, fill=WHITE)
    return smooth(64, 64, draw_line)


def card_mask(width, height, radius):
    return smooth(width, height, lambda draw, s: draw.rounded_rectangle(
        (0, 0, width * s - 1, height * s - 1), radius=radius * s, fill=WHITE))


def cogs_icon(size):
    """Settings: three cogs in a triangle, as in the v2 home screen design."""
    def draw_cogs(draw, s):
        unit = size * s / 24  # drawn on a 24-unit grid, like the design's SVG
        line = round(1.5 * unit)
        for cx, cy, turn in ((12, 6.8, 0), (7.4, 15.2, 22.5), (16.6, 15.2, 22.5)):
            x, y = cx * unit, cy * unit
            body, hole, tooth = 3 * unit, 1 * unit, 4.1 * unit
            draw.ellipse((x - body, y - body, x + body, y + body), outline=WHITE, width=line)
            draw.ellipse((x - hole, y - hole, x + hole, y + hole), outline=WHITE, width=line)
            for k in range(8):
                angle = math.radians(turn + k * 45)
                draw.line(
                    (x + body * math.cos(angle), y + body * math.sin(angle),
                     x + tooth * math.cos(angle), y + tooth * math.sin(angle)),
                    fill=WHITE, width=line,
                )
    return smooth(size, size, draw_cogs)


def search_icon(size):
    """Search: a magnifying glass, drawn with the same line weight as the cogs."""
    def draw_glass(draw, s):
        unit = size * s / 24
        line = round(1.8 * unit)
        cx, cy, r = 10.5 * unit, 10.5 * unit, 6 * unit
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE, width=line)
        draw.line((15 * unit, 15 * unit, 20.5 * unit, 20.5 * unit), fill=WHITE, width=line)
        end = line / 2
        draw.ellipse((20.5 * unit - end, 20.5 * unit - end, 20.5 * unit + end, 20.5 * unit + end), fill=WHITE)
    return smooth(size, size, draw_glass)


def sparkle_icon(size):
    """Something to watch: a large four-pointed sparkle and a small one, drawn with the same
    line weight as the cogs and the magnifying glass."""
    def star(cx, cy, r, waist):
        points = []
        for k in range(8):
            angle = math.radians(k * 45 - 90)
            reach = r if k % 2 == 0 else r * waist
            points.append((cx + reach * math.cos(angle), cy + reach * math.sin(angle)))
        return points

    def draw_sparkles(draw, s):
        unit = size * s / 24
        line = round(1.6 * unit)
        big = star(10 * unit, 13.5 * unit, 8.2 * unit, 0.3)
        draw.line(big + big[:2], fill=WHITE, width=line, joint="curve")
        small = star(18.6 * unit, 5.6 * unit, 3.6 * unit, 0.32)
        draw.polygon(small, fill=WHITE)
    return smooth(size, size, draw_sparkles)


# Toggles on the detail page --------------------------------------------------------------

CHECK_POINTS = ((6.5, 12.5), (10.2, 16.2), (17.5, 8.2))


def check_icon(size):
    """Watched, off: a plain check mark."""
    def draw_check(draw, s):
        unit = size * s / 24
        points = [(x * unit, y * unit) for x, y in CHECK_POINTS]
        draw.line(points, fill=WHITE, width=round(2.2 * unit), joint="curve")
    return smooth(size, size, draw_check)


def check_circle_icon(size):
    """Watched, on: a solid circle with the check mark cut out of it."""
    image = smooth(size, size, lambda draw, s: draw.ellipse(
        (1.5 * size * s / 24, 1.5 * size * s / 24, 22.5 * size * s / 24, 22.5 * size * s / 24), fill=WHITE))
    hole = check_icon(size)
    alpha = image.getchannel("A")
    cut = Image.eval(hole.getchannel("A"), lambda value: 255 - value)
    image.putalpha(Image.composite(alpha, Image.new("L", alpha.size, 0), cut))
    return image


def heart_shape(unit):
    """A heart on the 24-unit grid, as a polygon."""
    points = []
    for step in range(120):
        t = 2 * math.pi * step / 120
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append(((12 + x * 0.58) * unit, (11.2 - y * 0.58) * unit))
    return points


def heart_icon(size, filled):
    """Favourite: an outline heart when off, a solid one when on."""
    def draw_heart(draw, s):
        unit = size * s / 24
        if filled:
            draw.polygon(heart_shape(unit), fill=WHITE)
        else:
            draw.line(heart_shape(unit) + heart_shape(unit)[:2], fill=WHITE, width=round(1.9 * unit), joint="curve")
    return smooth(size, size, draw_heart)


def later_icon(size, filled):
    """Watch later: a bookmark, outlined when off, solid when the film is on the list."""
    def draw_bookmark(draw, s):
        u = size * s / 24
        shape = [(6 * u, 3.5 * u), (18 * u, 3.5 * u), (18 * u, 20.5 * u), (12 * u, 15.5 * u), (6 * u, 20.5 * u)]
        if filled:
            draw.polygon(shape, fill=WHITE)
        else:
            draw.line(shape + shape[:2], fill=WHITE, width=round(1.9 * u), joint="curve")
    return smooth(size, size, draw_bookmark)


# Player OSD ---------------------------------------------------------------------------

FONTS = MEDIA.parent.parent.parent / "skin_patch" / "fonts"


def ht_detail_icons():
    """HT Black's film page icons, white outlines on clear (24-unit grid, as the mockup's):
    Cinema mode (a clapperboard), Trailer (a screen with a play mark), Audio and subtitles (a
    screen with caption lines) and More (three dots)."""
    def line(u):
        return round(1.8 * u)

    def cinema(draw, u):
        draw.polygon([(3.5 * u, 8.5 * u), (19.1 * u, 4.3 * u), (20 * u, 7.6 * u), (4.4 * u, 11.8 * u)],
                     outline=WHITE, width=line(u))
        for x in (7.2, 11.6, 16):
            draw.line([(x * u, (7.5 - (x - 7.2) * 0.27) * u), ((x + 2.6) * u, (9.9 - (x - 7.2) * 0.27) * u)],
                      fill=WHITE, width=line(u))
        draw.rounded_rectangle((4 * u, 11.5 * u, 20 * u, 20 * u), radius=1.2 * u, outline=WHITE, width=line(u))

    def trailer(draw, u):
        draw.rounded_rectangle((3 * u, 5 * u, 21 * u, 19 * u), radius=2 * u, outline=WHITE, width=line(u))
        draw.polygon([(10 * u, 9 * u), (15 * u, 12 * u), (10 * u, 15 * u)], fill=WHITE)

    def tracks(draw, u):
        draw.rounded_rectangle((3 * u, 5 * u, 21 * u, 19 * u), radius=2 * u, outline=WHITE, width=line(u))
        for (x1, y), x2 in (((7, 15), 11), ((13, 15), 17), ((7, 11), 17)):
            draw.line([(x1 * u, y * u), (x2 * u, y * u)], fill=WHITE, width=line(u))

    def more(draw, u):
        for x in (6, 12, 18):
            draw.ellipse(((x - 1.8) * u, 10.2 * u, (x + 1.8) * u, 13.8 * u), fill=WHITE)

    for name, paint in (("cinema", cinema), ("trailer", trailer), ("tracks", tracks), ("more", more)):
        save(smooth(96, 96, lambda draw, s, paint=paint: paint(draw, 96 * s / 24)), f"jellyelec-ht-{name}.png")


def web_osd_textures():
    """The Jellyfin web style player controls: the focused button's dark circle (its icon
    turns blue), and the chapter and credits marks on the bar."""
    def focus_circle(draw, s):
        draw.ellipse((2 * s, 2 * s, 94 * s - 1, 94 * s - 1), fill=(0, 0, 0, 170))
        draw.ellipse((2 * s, 2 * s, 94 * s - 1, 94 * s - 1), outline=(0, 164, 220, 110), width=2 * s)
    save(smooth(96, 96, focus_circle), "jellyelec-osd-web-focus.png")

    # A chapter mark: a thin upright line in the middle of a clear texture (the bar's ranges
    # control stretches it to its height), and the credits' wider one.
    tick = Image.new("RGBA", (6, 32), (255, 255, 255, 0))
    ImageDraw.Draw(tick).rectangle((2, 0, 3, 31), fill=(255, 255, 255, 160))
    save(tick, "jellyelec-osd-tick.png")
    credits = Image.new("RGBA", (6, 32), (255, 255, 255, 0))
    ImageDraw.Draw(credits).rectangle((1, 0, 4, 31), fill=WHITE)
    save(credits, "jellyelec-osd-tick-credits.png")


def range_bar():
    """The weather forecast's temperature range: blue (cold) to lilac (warm), left to right."""
    width, height = 256, 8
    image = Image.new("RGBA", (width, height))
    start, end = (0x5C, 0xC8, 0xEE), (0xC8, 0x8B, 0xDC)
    for x in range(width):
        share = x / (width - 1)
        colour = tuple(round(a + (b - a) * share) for a, b in zip(start, end)) + (255,)
        for y in range(height):
            image.putpixel((x, y), colour)
    return image


def dark_focus_white_ring(size, radius):
    """As dark_focus, with a white ring, for a colordiffuse to tint: only the ring takes the
    colour (the fill is black). Need a suggestion?'s choices use it: blue, or lilac once chosen."""
    def paint(draw, s):
        box = (0, 0, size * s - 1, size * s - 1)
        draw.rounded_rectangle(box, radius=radius * s, fill=(0, 0, 0, 170))
        draw.rounded_rectangle(box, radius=radius * s, outline=(255, 255, 255, 190), width=3 * s)
    return smooth(size, size, paint)


def dark_focus(size, radius):
    """HT Black's focus, as the Jellyfin web style OSD's: a dark fill inside a thin blue ring.
    For buttons and list rows, stretched with a border of the radius."""
    def paint(draw, s):
        box = (0, 0, size * s - 1, size * s - 1)
        draw.rounded_rectangle(box, radius=radius * s, fill=(0, 0, 0, 170))
        draw.rounded_rectangle(box, radius=radius * s, outline=(0, 164, 220, 150), width=2 * s)
    return smooth(size, size, paint)


def osd_icons():
    """The OSD buttons' icons, white on clear, drawn on a 24-unit grid like the others."""
    from PIL import ImageFont

    def stroke(unit):
        return round(2 * unit)

    def play(draw, u):
        draw.polygon([(8 * u, 5 * u), (19 * u, 12 * u), (8 * u, 19 * u)], fill=WHITE)

    def pause(draw, u):
        for left in (6.5, 14):
            draw.rounded_rectangle((left * u, 5 * u, (left + 3.5) * u, 19 * u), radius=1.2 * u, fill=WHITE)

    def stop(draw, u):
        draw.rounded_rectangle((6 * u, 6 * u, 18 * u, 18 * u), radius=2 * u, fill=WHITE)

    def skip(seconds, forward):
        def draw_skip(draw, u):
            # An open circle with an arrowhead at its top, and the seconds inside.
            box = (3.5 * u, 3.5 * u, 20.5 * u, 20.5 * u)
            if forward:
                draw.arc(box, start=-60, end=250, fill=WHITE, width=stroke(u))
                draw.polygon([(14.8 * u, 3.9 * u), (11.4 * u, 1.2 * u), (11.6 * u, 6.8 * u)], fill=WHITE)
            else:
                draw.arc(box, start=-70, end=240, fill=WHITE, width=stroke(u))
                draw.polygon([(9.2 * u, 3.9 * u), (12.6 * u, 1.2 * u), (12.4 * u, 6.8 * u)], fill=WHITE)
            font = ImageFont.truetype(str(FONTS / "Inter-SemiBold.otf"), round(7.2 * u))
            draw.text((12 * u, 12.6 * u), str(seconds), font=font, fill=WHITE, anchor="mm")
        return draw_skip

    def chapters(draw, u):
        for y in (6.5, 12, 17.5):
            draw.ellipse((3.6 * u, (y - 1.4) * u, 6.4 * u, (y + 1.4) * u), fill=WHITE)
            draw.rounded_rectangle((9 * u, (y - 1) * u, 21 * u, (y + 1) * u), radius=1 * u, fill=WHITE)

    def audio(draw, u):
        draw.polygon([(3 * u, 9 * u), (7 * u, 9 * u), (12 * u, 4.5 * u), (12 * u, 19.5 * u),
                      (7 * u, 15 * u), (3 * u, 15 * u)], fill=WHITE)
        for radius in (4, 7.5):
            draw.arc(((12 - radius) * u, (12 - radius) * u, (12 + radius) * u, (12 + radius) * u),
                     start=-50, end=50, fill=WHITE, width=stroke(u))

    def subtitles(draw, u):
        draw.rounded_rectangle((2.5 * u, 4.5 * u, 21.5 * u, 19.5 * u), radius=3 * u, outline=WHITE, width=stroke(u))
        for y, (start, end) in ((11, (6, 12.5)), (11, (14.5, 18)), (15, (6, 9.5)), (15, (11.5, 18))):
            draw.rounded_rectangle((start * u, (y - 1) * u, end * u, (y + 1) * u), radius=1 * u, fill=WHITE)

    def info(draw, u):
        draw.ellipse((3 * u, 3 * u, 21 * u, 21 * u), outline=WHITE, width=stroke(u))
        draw.ellipse((10.7 * u, 6.6 * u, 13.3 * u, 9.2 * u), fill=WHITE)
        draw.rounded_rectangle((10.9 * u, 10.6 * u, 13.1 * u, 17.4 * u), radius=1 * u, fill=WHITE)

    def sound(draw, u):
        # The Sound view: a dot with sound spreading out to either side.
        draw.ellipse((9.6 * u, 9.6 * u, 14.4 * u, 14.4 * u), fill=WHITE)
        for radius in (5.5, 9):
            box = ((12 - radius) * u, (12 - radius) * u, (12 + radius) * u, (12 + radius) * u)
            draw.arc(box, start=-40, end=40, fill=WHITE, width=stroke(u))
            draw.arc(box, start=140, end=220, fill=WHITE, width=stroke(u))

    def live(draw, u):
        # Skip to the end: a play arrow up against a bar.
        draw.polygon([(5 * u, 5.5 * u), (15.5 * u, 12 * u), (5 * u, 18.5 * u)], fill=WHITE)
        draw.rounded_rectangle((16.5 * u, 5.5 * u, 19.5 * u, 18.5 * u), radius=1.2 * u, fill=WHITE)

    icons = {
        "play": play, "pause": pause, "stop": stop, "back": skip(10, False), "forward": skip(30, True),
        "back30": skip(30, False), "forward10": skip(10, True), "live": live,
        "chapters": chapters, "audio": audio, "subtitles": subtitles, "info": info, "sound": sound,
    }
    for name, draw_icon in icons.items():
        def paint(draw, s, draw_icon=draw_icon):
            draw_icon(draw, 96 * s / 24)
        save(smooth(96, 96, paint), f"jellyelec-osd-{name}.png")

    # The buttons' own circle: a light fill inside a bright ring, so an unfocused button stands
    # out on a projector, where "dark" behind it is never truly black. Coloured here.
    save(smooth(96, 96, lambda draw, s: draw.ellipse(
        (2 * s, 2 * s, 94 * s - 1, 94 * s - 1), fill=(255, 255, 255, 56),
        outline=(255, 255, 255, 230), width=4 * s)), "jellyelec-osd-button.png")
    # Focused: the same circle, with the ring in Jellyfin blue (and a touch thicker).
    save(smooth(96, 96, lambda draw, s: draw.ellipse(
        (3 * s, 3 * s, 93 * s - 1, 93 * s - 1), fill=(0, 164, 220, 70),
        outline=(0, 164, 220, 255), width=6 * s)), "jellyelec-osd-button-focus.png")


# Weather -----------------------------------------------------------------------------

def weather_icons():
    """Simple white weather glyphs on a 24-unit grid, drawn filled so they read at 36px."""
    def sun(draw, u, cx=12, cy=12, r=4.2, rays=True):
        draw.ellipse(((cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u), fill=WHITE)
        if rays:
            for k in range(8):
                a = math.radians(k * 45)
                draw.line(((cx + 6.4 * math.cos(a)) * u, (cy + 6.4 * math.sin(a)) * u,
                           (cx + 8.8 * math.cos(a)) * u, (cy + 8.8 * math.sin(a)) * u),
                          fill=WHITE, width=round(1.6 * u))

    def moon(draw, u, cx=12, cy=12, r=7):
        draw.ellipse(((cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u), fill=WHITE)
        draw.ellipse(((cx - r + 4.5) * u, (cy - r - 2.5) * u, (cx + r + 4.5) * u, (cy + r - 2.5) * u),
                     fill=(255, 255, 255, 0))

    def cloud(draw, u, dx=0.0, dy=0.0, gap=False):
        shapes = [(4, 10, 12, 18), (8, 5, 17, 14), (13, 9, 21, 17)]
        fill = (255, 255, 255, 0) if gap else WHITE
        grow = 1.4 if gap else 0
        for x0, y0, x1, y1 in shapes:
            draw.ellipse(((x0 + dx - grow) * u, (y0 + dy - grow) * u, (x1 + dx + grow) * u, (y1 + dy + grow) * u), fill=fill)
        draw.rectangle(((8 + dx - grow) * u, (13 + dy - grow) * u, (17 + dx + grow) * u, (18 + dy + grow) * u), fill=fill)

    def drops(draw, u):
        for x in (8, 12, 16):
            draw.line(((x + 1) * u, 19.5 * u, x * u, 22.5 * u), fill=WHITE, width=round(1.6 * u))

    def flakes(draw, u):
        for x in (8, 12, 16):
            draw.ellipse(((x - 1.1) * u, 20 * u, (x + 1.1) * u, 22.2 * u), fill=WHITE)

    def bolt(draw, u):
        draw.polygon([(13 * u, 17 * u), (9.5 * u, 21 * u), (12 * u, 21 * u), (10.5 * u, 24 * u),
                      (15 * u, 19.5 * u), (12.5 * u, 19.5 * u), (14 * u, 17 * u)], fill=WHITE)

    def lines(draw, u, rows, lengths):
        for y, (x0, x1) in zip(rows, lengths):
            draw.line((x0 * u, y * u, x1 * u, y * u), fill=WHITE, width=round(1.8 * u))

    def up(cloud_dy=-3):
        return lambda draw, u: cloud(draw, u, dy=cloud_dy)

    icons = {
        "sun": lambda d, u: sun(d, u),
        "moon": lambda d, u: moon(d, u),
        "cloud": lambda d, u: cloud(d, u, dy=1),
        "partly": lambda d, u: (sun(d, u, 9, 9, 3.6, rays=False), cloud(d, u, 2, 4, gap=True), cloud(d, u, 2, 4)),
        "partly-night": lambda d, u: (moon(d, u, 9, 9, 5.5), cloud(d, u, 2, 4, gap=True), cloud(d, u, 2, 4)),
        "rain": lambda d, u: (up()(d, u), drops(d, u)),
        "snow": lambda d, u: (up()(d, u), flakes(d, u)),
        "storm": lambda d, u: (up(-4)(d, u), bolt(d, u)),
        "fog": lambda d, u: lines(d, u, (7, 12, 17), ((4, 20), (2, 18), (6, 22))),
        "wind": lambda d, u: lines(d, u, (8, 12, 16), ((3, 17), (5, 21), (3, 14))),
    }
    for name, draw_icon in icons.items():
        def paint(draw, s, draw_icon=draw_icon):
            draw_icon(draw, 96 * s / 24)
        save(smooth(96, 96, paint), f"jellyelec-weather-{name}.png")


def spinner():
    """The busy spinner (DialogBusy.xml): a faint full ring, and a quarter arc with round ends
    that turns over it. Both white, coloured on screen."""
    size, thickness = 96, 8

    # PIL draws a ring's width inwards from its box, so the line's middle is half a width in.
    def ring(draw, s):
        draw.ellipse((0, 0, size * s - 1, size * s - 1), outline=WHITE, width=thickness * s)

    def arc(draw, s):
        draw.arc((0, 0, size * s - 1, size * s - 1), start=-90, end=0, fill=WHITE, width=thickness * s)
        # Round ends, where the arc starts (top) and stops (right).
        centre, radius, cap = size * s / 2, (size - thickness) * s / 2, thickness * s / 2
        for angle in (-90, 0):
            x = centre + radius * math.cos(math.radians(angle))
            y = centre + radius * math.sin(math.radians(angle))
            draw.ellipse((x - cap, y - cap, x + cap, y + cap), fill=WHITE)

    save(smooth(size, size, ring), "jellyelec-spinner-ring.png")
    save(smooth(size, size, arc), "jellyelec-spinner-arc.png")


def main():
    print(f"Writing to {MEDIA}")
    # Over the backdrop: solid on the left, clear by just past the middle; clear at the top,
    # solid at the bottom, where the rows start.
    save(fade(512, [(0, 255), (0.22, 217), (0.55, 0), (1, 0)], horizontal=True), "jellyelec-fade-left.png")
    save(fade(512, [(0, 0), (1, 255)], horizontal=False), "jellyelec-fade-bottom.png")
    # Stretchable with <texture border="...">: pills and pill outlines for the library bar,
    # rings for focused cards.
    save(rounded_box(64, 32), "jellyelec-pill.png")
    # A box with gently rounded corners, stretched with border="16" (rows and panels).
    save(rounded_box(64, 16), "jellyelec-box.png")
    save(rounded_ring(64, 18, 4), "jellyelec-ring.png")
    save(rounded_ring(64, 32, 3), "jellyelec-pill-ring.png")
    save(library_focus_pill(), "jellyelec-library-focus.png")
    save(library_underline(), "jellyelec-library-underline.png")
    # Media badges (4K, DOLBY VISION...): an outline, stretched with border="10".
    save(smooth(64, 36, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 64 * s - 1, 36 * s - 1), radius=8 * s, outline=WHITE, width=2 * s)), "jellyelec-badge.png")
    # Rounded corners for posters, used as <texture diffuse="...">.
    save(card_mask(180, 270, 12), "jellyelec-mask-poster.png")
    # HT Black's film page poster: big, with only slightly rounded corners.
    save(card_mask(560, 840, 10), "jellyelec-mask-poster-large.png")
    save(card_mask(384, 216, 14), "jellyelec-mask-landscape.png")
    save(cogs_icon(96), "jellyelec-icon-settings.png")
    save(search_icon(96), "jellyelec-icon-search.png")
    save(sparkle_icon(96), "jellyelec-icon-something.png")
    # The spotlight's position dots: the current one is a short pill, drawn at the size it's
    # shown (28 x 10), so it needs no stretching.
    save(smooth(28, 10, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 28 * s - 1, 10 * s - 1), radius=5 * s, fill=WHITE)), "jellyelec-dot-pill.png")
    # Cast headshots: round, with a round ring when focused.
    save(smooth(180, 180, lambda draw, s: draw.ellipse((0, 0, 180 * s - 1, 180 * s - 1), fill=WHITE)),
         "jellyelec-mask-round.png")
    save(smooth(196, 196, lambda draw, s: draw.ellipse(
        (0, 0, 196 * s - 1, 196 * s - 1), outline=WHITE, width=4 * s)), "jellyelec-ring-round.png")
    # Headshots are 2:3 photos; Kodi stretches a mask over the whole photo before cropping it,
    # so the mask is 2:3 too, with the circle in its top part (where the face is).
    save(smooth(180, 270, lambda draw, s: draw.ellipse((0, 0, 180 * s - 1, 180 * s - 1), fill=WHITE)),
         "jellyelec-mask-headshot.png")
    # Over fanart: badges and chips with a dark fill, so they stand out on bright pictures.
    # Coloured here, so they're used without colordiffuse.
    save(smooth(64, 36, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 64 * s - 1, 36 * s - 1), radius=8 * s, fill=(*BACKGROUND, 190),
        outline=(242, 242, 245, 170), width=2 * s)), "jellyelec-badge-filled.png")
    save(smooth(64, 36, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 64 * s - 1, 36 * s - 1), radius=18 * s, fill=(*BACKGROUND, 200),
        outline=(255, 255, 255, 46), width=2 * s)), "jellyelec-chip.png")
    save(check_icon(96), "jellyelec-icon-check.png")
    save(check_circle_icon(96), "jellyelec-icon-check-on.png")
    save(heart_icon(96, filled=False), "jellyelec-icon-heart.png")
    save(heart_icon(96, filled=True), "jellyelec-icon-heart-on.png")
    save(later_icon(96, filled=False), "jellyelec-icon-later.png")
    save(later_icon(96, filled=True), "jellyelec-icon-later-on.png")
    ht_detail_icons()
    web_osd_textures()
    save(dark_focus(64, 32), "jellyelec-focus-pill.png")
    save(dark_focus(64, 16), "jellyelec-focus-box.png")
    # For the HT Black menu's smaller entries (Search): 52 high, as its focus bar is, since a
    # bar shorter than the 64 texture's rounded ends drew a stray mark at its tip.
    save(dark_focus(52, 26), "jellyelec-focus-pill-small.png")
    save(dark_focus_white_ring(64, 32), "jellyelec-focus-pill-ring.png")
    save(range_bar(), "jellyelec-range.png")
    start_card()
    sound_view()
    weather_icons()
    osd_icons()
    spinner()


# The media badge card shown when playback starts (start_card.py) -----------------------

# Jellyfin's purple and blue: Dolby Vision and HDR badges, and Atmos and DTS:X.
PURPLE = (170, 92, 195)
BLUE = (0, 164, 220)
# Badge textures have room around the badge for a glow, so they line up whatever the glow.
GLOW_ROOM = 12


def start_card():
    # The card: dark and see-through, with a faint edge. Stretched with border="24".
    save(smooth(96, 96, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 96 * s - 1, 96 * s - 1), radius=20 * s, fill=(*BACKGROUND, 165),
        outline=(255, 255, 255, 34), width=2 * s)), "jellyelec-startcard.png")
    # Its accent: a thin bar down the left, purple fading into blue.
    bar = Image.new("RGBA", (6, 128))
    for y in range(128):
        mix = y / 127
        colour = tuple(round(a + (b - a) * mix) for a, b in zip(PURPLE, BLUE))
        for x in range(6):
            bar.putpixel((x, y), (*colour, 160))
    mask = smooth(6, 128, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 6 * s - 1, 128 * s - 1), radius=3 * s, fill=WHITE))
    bar.putalpha(Image.eval(mask.getchannel("A"), lambda alpha: alpha * 160 // 255))
    save(bar, "jellyelec-startcard-accent.png")
    # Badges, stretched with border="22": plain, and tinted with a soft glow behind.
    save(start_badge(None), "jellyelec-startcard-badge.png")
    save(start_badge(PURPLE), "jellyelec-startcard-badge-hdr.png")
    save(start_badge(BLUE), "jellyelec-startcard-badge-immersive.png")


def start_badge(colour):
    width, height = 64 + 2 * GLOW_ROOM, 36 + 2 * GLOW_ROOM
    box = (GLOW_ROOM * SCALE, GLOW_ROOM * SCALE, (width - GLOW_ROOM) * SCALE - 1, (height - GLOW_ROOM) * SCALE - 1)
    image = Image.new("RGBA", (width * SCALE, height * SCALE), (0, 0, 0, 0))
    if colour:
        glow = Image.new("RGBA", image.size, (*colour, 0))
        ImageDraw.Draw(glow).rounded_rectangle(box, radius=8 * SCALE, fill=(*colour, 45))
        image = Image.alpha_composite(image, glow.filter(ImageFilter.GaussianBlur(5 * SCALE)))
        # Muted: a light tint, and an outline part way to the plain badges' grey.
        fill = tuple(round(b + (c - b) * 0.10) for b, c in zip(BACKGROUND, colour))
        outline = (*(round(c + (g - c) * 0.5) for c, g in zip(colour, (200, 200, 205))), 200)
    else:
        fill, outline = BACKGROUND, (242, 242, 245, 170)
    badge = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(badge).rounded_rectangle(box, radius=8 * SCALE, fill=(*fill, 225), outline=outline, width=2 * SCALE)
    image = Image.alpha_composite(image, badge)
    return image.resize((width, height), Image.LANCZOS)


# The Sound view during playback (sound_view.py) ----------------------------------------

def sound_view():
    # The room's lines, drawn with the view's own projection (sound_room.py), so the dots
    # sound_view.py places line up with them. One texture per layout, at the room's size.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "lib"))
    import sound_room

    colours = {
        "grid": ((140, 170, 255, 20), 1),
        "wall": ((170, 190, 255, 30), 1),
        "floor": ((170, 190, 255, 70), 1.4),
        "screen": ((190, 210, 255, 90), 1.4),
    }
    for layout, places in sound_room.LAYOUTS.items():
        left, top, width, height = places["room"]
        room = sound_room.Projection(0, 0, width * SCALE, height * SCALE)
        image = Image.new("RGBA", (width * SCALE, height * SCALE), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        # The screen, faintly filled.
        corners = [room.point(x, 1, z)[:2] for x, z in ((-0.62, 0.12), (0.62, 0.12), (0.62, 0.78), (-0.62, 0.78))]
        draw.polygon(corners, fill=(160, 190, 255, 14))
        # The seat.
        sx, sy, _ = room.point(0, -0.25, 0)
        rx, ry = 0.035 * width * SCALE / 1.5, 0.012 * width * SCALE / 1.5
        draw.ellipse((sx - rx, sy - ry, sx + rx, sy + ry), fill=(255, 255, 255, 26))
        for kind in ("grid", "wall", "floor", "screen"):
            colour, line_width = colours[kind]
            for (x1, y1), (x2, y2), line_kind in room.lines():
                if line_kind == kind:
                    draw.line((x1, y1, x2, y2), fill=colour, width=max(1, round(line_width * SCALE)))
        save(image.resize((width, height), Image.LANCZOS), f"jellyelec-sound-room-{layout}.png")

    # The panel: dark and see-through, with a faint edge, as the badge card's. Stretched with
    # border="28".
    save(smooth(112, 112, lambda draw, s: draw.rounded_rectangle(
        (0, 0, 112 * s - 1, 112 * s - 1), radius=26 * s, fill=(*BACKGROUND, 200),
        outline=(255, 255, 255, 30), width=2 * s)), "jellyelec-sound-panel.png")

    # A speaker's glow: white, fading out, coloured and dimmed by its colour diffuse.
    size = 128
    glow = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    for y in range(size):
        for x in range(size):
            distance = math.hypot(x - size / 2 + 0.5, y - size / 2 + 0.5) / (size / 2)
            alpha = max(0.0, 1 - distance) ** 2
            glow.putpixel((x, y), (255, 255, 255, round(alpha * 255)))
    save(glow, "jellyelec-sound-glow.png")
    # A speaker: a small rounded square.
    save(smooth(16, 16, lambda draw, s: draw.rounded_rectangle(
        (1 * s, 1 * s, 15 * s - 1, 15 * s - 1), radius=3 * s, fill=WHITE)), "jellyelec-sound-speaker.png")

    # An object: a bright core in a purple ring, in a soft purple glow.
    size = 96
    purple = (170, 92, 195)
    halo = Image.new("RGBA", (size * SCALE, size * SCALE), (*purple, 0))
    ImageDraw.Draw(halo).ellipse((22 * SCALE, 22 * SCALE, 74 * SCALE, 74 * SCALE), fill=(214, 150, 240, 150))
    halo = halo.filter(ImageFilter.GaussianBlur(9 * SCALE))
    dot = Image.new("RGBA", halo.size, (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse((36 * SCALE, 36 * SCALE, 60 * SCALE, 60 * SCALE), fill=(246, 233, 251, 255),
                                outline=(*purple, 235), width=3 * SCALE)
    save(Image.alpha_composite(halo, dot).resize((size, size), Image.LANCZOS), "jellyelec-sound-object.png")
    # Its shadow on the floor, under an object in the air.
    save(smooth(48, 16, lambda draw, s: draw.ellipse(
        (1 * s, 1 * s, 47 * s - 1, 15 * s - 1), fill=(*purple, 70))), "jellyelec-sound-shadow.png")


if __name__ == "__main__":
    main()
