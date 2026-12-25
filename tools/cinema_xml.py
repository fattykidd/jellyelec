"""Generates Cinema mode's cards (jellyelec-cinema.xml): Coming up, before each trailer, and
Our feature presentation, before the film.

Run from anywhere:  python3 tools/cinema_xml.py
"""

import pathlib

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

PURPLE = "FFAA5CC3"
LILAC = "FFC88BDC"
PALE_LILAC = "FFE2CBEA"
WHITE = "FFFFFFFF"
LIGHT = "FFB7B9C6"
MUTED = "FF8D90A0"
DIM = "FF6E7182"

KIND = "String.IsEqual(Window.Property(kind),{})"
ONE_LINE = "String.IsEqual(Window.Property(title_lines),1)"

POSTER_LEFT, POSTER_TOP, POSTER_W, POSTER_H = 240, 200, 400, 600
COLUMN_LEFT = POSTER_LEFT + POSTER_W + 80
COLUMN_W = 1920 - COLUMN_LEFT - 160
TITLE_LINE = 112  # JE_Title's line height


def control(kind, left, top, width, height, body, control_id=None):
    ident = f' id="{control_id}"' if control_id else ""
    lines = [f'<control type="{kind}"{ident}>', f"    <left>{left}</left>", f"    <top>{top}</top>",
             f"    <width>{width}</width>", f"    <height>{height}</height>"]
    lines += [f"    {line}" for line in body]
    lines.append("</control>")
    return "\n".join(lines) + "\n"


def image(left, top, width, height, texture, attributes="", diffuse=None, aspect=None, visible=None):
    body = []
    if aspect:
        body.append(f"<aspectratio{aspect[1]}>{aspect[0]}</aspectratio>")
    body.append(f"<texture{attributes}>{texture}</texture>")
    if diffuse:
        body.append(f"<colordiffuse>{diffuse}</colordiffuse>")
    if visible:
        body.append(f"<visible>{visible}</visible>")
    return control("image", left, top, width, height, body)


def label(left, top, width, height, text, font, colour, align="left", visible=None):
    body = [f"<align>{align}</align>", "<aligny>center</aligny>", f"<font>{font}</font>",
            f"<textcolor>{colour}</textcolor>", f"<label>{text}</label>"]
    if visible:
        body.append(f"<visible>{visible}</visible>")
    return control("label", left, top, width, height, body)


def indent(text, spaces):
    pad = " " * spaces
    return "".join(pad + line + "\n" if line else "\n" for line in text.splitlines())


def group(visible, body, extra=""):
    return f'''<control type="group">
    <visible>{visible}</visible>
{extra}{indent(body, 4)}</control>
'''


def coming_up():
    """Before each trailer: its film's poster, title and details, and a countdown."""
    out = image(0, 0, 1920, 1080, "$INFO[Window.Property(fanart)]", ' background="true"',
                diffuse="40FFFFFF", aspect=("scale", ""))
    out += image(POSTER_LEFT - 6, POSTER_TOP - 6, POSTER_W + 12, POSTER_H + 12, "jellyelec-ring.png",
                 ' border="18"', diffuse="66C88BDC")
    out += image(POSTER_LEFT, POSTER_TOP, POSTER_W, POSTER_H, "$INFO[Window.Property(poster)]",
                 ' background="true" diffuse="jellyelec-mask-poster.png"', aspect=("scale", ""))

    top = 250
    out += image(COLUMN_LEFT, top, 260, 52, "jellyelec-badge.png", ' border="10"', diffuse=LILAC)
    out += label(COLUMN_LEFT, top, 260, 52, "COMING UP", "JE_LabelBold", PALE_LILAC, align="center")
    out += label(COLUMN_LEFT + 284, top, 500, 52, "$INFO[Window.Property(count)]", "JE_Label", MUTED)
    out += control("textbox", COLUMN_LEFT, top + 76, COLUMN_W, 2 * TITLE_LINE, [
        "<font>JE_Title</font>", f"<textcolor>{WHITE}</textcolor>",
        "<label>$INFO[Window.Property(title)]</label>"])
    below = label(COLUMN_LEFT, top + 76 + 2 * TITLE_LINE + 12, COLUMN_W, 44,
                  "$INFO[Window.Property(meta)]", "JE_Heading", LIGHT)
    countdown_top = top + 76 + 2 * TITLE_LINE + 92
    below += image(COLUMN_LEFT, countdown_top, 88, 88, "jellyelec-pill-ring.png", ' border="32"', diffuse=LILAC)
    below += label(COLUMN_LEFT, countdown_top, 88, 88, "$INFO[Window.Property(countdown)]",
                   "JE_Headline", WHITE, align="center")
    below += label(COLUMN_LEFT + 112, countdown_top, 600, 88, "Starts in a moment", "JE_Label", MUTED)
    # A one-line title brings the rest up a line.
    out += f'''<control type="group">
    <animation effect="slide" end="0,-{TITLE_LINE}" time="0" condition="{ONE_LINE}">Conditional</animation>
{indent(below, 4)}</control>
'''
    out += label(POSTER_LEFT, 980, 900, 44, "$INFO[Window.Property(then)]", "JE_Label", DIM)
    out += label(1000, 980, 800, 44, "OK  Start now      Back  Skip to the feature", "JE_Label", DIM, align="right")
    return out


def feature():
    """Before the film: Our feature presentation, its logo (or title) and details."""
    out = image(700, 340, 520, 2, "jellyelec-white.png", diffuse=PURPLE)
    out += label(0, 372, 1920, 50, "O U R    F E A T U R E    P R E S E N T A T I O N",
                 "JE_Heading", LILAC, align="center")
    out += image(580, 450, 760, 200, "$INFO[Window.Property(logo)]", ' background="true"',
                 aspect=("keep", ' align="center" aligny="center"'),
                 visible="!String.IsEmpty(Window.Property(logo))")
    out += label(0, 490, 1920, 120, "$INFO[Window.Property(title)]", "JE_Title", WHITE, align="center",
                 visible="String.IsEmpty(Window.Property(logo))")
    out += label(0, 676, 1920, 44, "$INFO[Window.Property(meta)]", "JE_Heading", MUTED, align="center")
    out += image(700, 748, 520, 2, "jellyelec-white.png", diffuse=PURPLE)
    fade = ('    <animation effect="fade" start="100" end="0" time="900" '
            'condition="!String.IsEmpty(Window.Property(fading))">Conditional</animation>\n')
    return group("true", out, extra=fade)


body = (
    image(0, 0, 1920, 1080, "jellyelec-white.png", diffuse="FF000000")
    # Something to hold focus, so OK and Back reach the card.
    + control("button", 0, 0, 1, 1, ["<texturefocus>-</texturefocus>", "<texturenofocus>-</texturenofocus>"],
              control_id=10)
    + group(KIND.format("coming"), coming_up())
    + group(KIND.format("feature"), feature())
)

page = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    Cinema mode's cards. Generated by tools/cinema_xml.py; filled by
    resources/lib/cinema_mode.py through window properties:
      kind          coming (before a trailer) or feature (before the film)
      title, poster, fanart, logo, meta   the film shown
      title_lines   1 or 2: how many lines the title takes on the Coming up card
      count, then   "Trailer 1 of 2", and what's after it
      countdown     seconds left
      fading        set as the Feature presentation card fades to black
-->
<window type="dialog">
    <defaultcontrol always="true">10</defaultcontrol>
    <animation effect="fade" start="0" end="100" time="600">WindowOpen</animation>
    <animation effect="fade" start="100" end="0" time="400">WindowClose</animation>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''

(SKIN / "jellyelec-cinema.xml").write_text(page, encoding="utf-8")
print("Wrote jellyelec-cinema.xml")
