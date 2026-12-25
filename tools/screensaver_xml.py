"""Generates JellyELEC's screensaver (jellyelec-screensaver.xml): Now Showing or Fanart while
the box sits idle, and the paused film's picture (then a dim clock) while a film is paused.

Run from anywhere:  python3 tools/screensaver_xml.py
"""

import pathlib

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

BLUE = "FF00A4DC"
PURPLE = "FFAA5CC3"
LILAC = "FFC88BDC"
PALE_LILAC = "FFE2CBEA"
WHITE = "FFFFFFFF"
TEXT = "FFF2F2F5"
SOFT = "FFD5D6DE"
LIGHT = "FFB7B9C6"
MUTED = "FF8D90A0"

MODE = "String.IsEqual(Window.Property(mode),{})"
STYLE = "String.IsEqual(Window.Property(style),{})"
FRONT = "String.IsEqual(Window.Property(front),{})"

# Now Showing: the poster on the left, the words beside it.
POSTER_LEFT, POSTER_TOP, POSTER_W, POSTER_H = 180, 120, 560, 840
COLUMN_LEFT = POSTER_LEFT + POSTER_W + 96
COLUMN_W = 900
COLUMN_TOP = 316  # with a one-line title; the column centres beside the poster
TITLE_LINE = 112  # JE_Title's line height
SMALL_TITLE_LINE = 66  # JE_Headline's
BODY_LINE = 41  # JE_Body's

# The dim clock's spots, as offsets from the middle; it moves to the next every minute.
DIM_SPOTS = ((-420, -220), (380, -180), (-320, 230), (430, 250), (0, -300), (0, 280))

# Fading in and out, for the two film layers and the paused and dim views.
CROSSFADE = '''    <animation type="Visible" reversible="false"><effect type="fade" start="0" end="100" time="1200"/></animation>
    <animation type="Hidden" reversible="false"><effect type="fade" start="100" end="0" time="1200"/></animation>
'''


def image(left, top, width, height, texture, extra="", diffuse=None, visible=None, keep=False, scale=False):
    lines = [f'<control type="image">', f"    <left>{left}</left>", f"    <top>{top}</top>",
             f"    <width>{width}</width>", f"    <height>{height}</height>"]
    if keep:
        lines.append("    <aspectratio align=\"left\" aligny=\"bottom\">keep</aspectratio>")
    elif scale:
        lines.append("    <aspectratio>scale</aspectratio>")
    lines.append(f"    <texture{extra}>{texture}</texture>")
    if diffuse:
        lines.append(f"    <colordiffuse>{diffuse}</colordiffuse>")
    if visible:
        lines.append(f"    <visible>{visible}</visible>")
    lines.append("</control>")
    return "\n".join(lines) + "\n"


def label(left, top, width, height, text, font, colour, align="left", visible=None, shadow=False):
    lines = ['<control type="label">', f"    <left>{left}</left>", f"    <top>{top}</top>",
             f"    <width>{width}</width>", f"    <height>{height}</height>",
             f"    <align>{align}</align>", "    <aligny>center</aligny>",
             f"    <font>{font}</font>", f"    <textcolor>{colour}</textcolor>"]
    if shadow:
        lines.append("    <shadowcolor>B3000000</shadowcolor>")
    lines.append(f"    <label>{text}</label>")
    if visible:
        lines.append(f"    <visible>{visible}</visible>")
    lines.append("</control>")
    return "\n".join(lines) + "\n"


def textbox(left, top, width, height, text, font, colour, visible=None):
    lines = ['<control type="textbox">', f"    <left>{left}</left>", f"    <top>{top}</top>",
             f"    <width>{width}</width>", f"    <height>{height}</height>",
             f"    <font>{font}</font>", f"    <textcolor>{colour}</textcolor>",
             f"    <label>{text}</label>"]
    if visible:
        lines.append(f"    <visible>{visible}</visible>")
    lines.append("</control>")
    return "\n".join(lines) + "\n"


def indent(text, spaces):
    pad = " " * spaces
    return "".join(pad + line + "\n" if line else "\n" for line in text.splitlines())


def prop(slot, name):
    return f"$INFO[Window.Property({slot}_{name})]"


def has(slot, name):
    return f"!String.IsEmpty(Window.Property({slot}_{name}))"


def lines_are(slot, value):
    return f"String.IsEqual(Window.Property({slot}_title_lines),{value})"


def badge(slot, number):
    return f'''<control type="button">
    <width min="40" max="400">auto</width>
    <height>44</height>
    <textoffsetx>16</textoffsetx>
    <align>center</align>
    <aligny>center</aligny>
    <font>JE_Small</font>
    <enable>false</enable>
    <disabledcolor>{LIGHT}</disabledcolor>
    <texturenofocus border="10" colordiffuse="66FFFFFF">jellyelec-badge.png</texturenofocus>
    <texturefocus border="10" colordiffuse="66FFFFFF">jellyelec-badge.png</texturefocus>
    <label>{prop(slot, f"badge{number}")}</label>
    <visible>{has(slot, f"badge{number}")}</visible>
</control>
'''


def now_showing(slot):
    """One film, cinema-lobby style: its fanart dark behind, the poster, and its details."""
    below_title = COLUMN_TOP + 76 + TITLE_LINE + 12
    out = image(0, 0, 1920, 1080, prop(slot, "fanart"), ' background="true"', diffuse="4DFFFFFF", scale=True)
    out += image(POSTER_LEFT - 6, POSTER_TOP - 6, POSTER_W + 12, POSTER_H + 12, "jellyelec-ring.png",
                 ' border="18"', diffuse="66C88BDC")
    out += image(POSTER_LEFT, POSTER_TOP, POSTER_W, POSTER_H, prop(slot, "poster"),
                 ' background="true" diffuse="jellyelec-mask-poster.png"', scale=True)

    column = image(COLUMN_LEFT, COLUMN_TOP, 300, 52, "jellyelec-badge.png", ' border="10"', diffuse=LILAC)
    column += label(COLUMN_LEFT, COLUMN_TOP, 300, 52, "NOW SHOWING", "JE_LabelBold", PALE_LILAC, align="center")
    column += label(COLUMN_LEFT + 324, COLUMN_TOP, 400, 52, "in your library", "JE_Label", MUTED)
    column += textbox(COLUMN_LEFT, COLUMN_TOP + 70, COLUMN_W, 2 * TITLE_LINE, prop(slot, "title"),
                      "JE_Title", WHITE, visible=f"!{lines_are(slot, 'small')}")
    column += textbox(COLUMN_LEFT, COLUMN_TOP + 76, COLUMN_W, 2 * SMALL_TITLE_LINE, prop(slot, "title"),
                      "JE_Headline", WHITE, visible=lines_are(slot, "small"))
    details = label(COLUMN_LEFT, below_title, COLUMN_W, 40, prop(slot, "meta"), "JE_Heading", LIGHT)
    details += textbox(COLUMN_LEFT, below_title + 56, COLUMN_W - 40, 3 * BODY_LINE, prop(slot, "plot"), "JE_Body", SOFT)
    details += f'''<control type="grouplist">
    <left>{COLUMN_LEFT}</left>
    <top>{below_title + 56 + 3 * BODY_LINE + 26}</top>
    <width>{COLUMN_W}</width>
    <height>44</height>
    <orientation>horizontal</orientation>
    <itemgap>14</itemgap>
{indent(badge(slot, 1) + badge(slot, 2) + badge(slot, 3), 4)}    <control type="label">
        <width max="560">auto</width>
        <height>44</height>
        <aligny>center</aligny>
        <font>JE_Label</font>
        <textcolor>{MUTED}</textcolor>
        <label>{prop(slot, "directed")}</label>
    </control>
</control>
'''
    # A two-line title pushes the details down a line and the column up half a line, to
    # stay centred beside the poster; a long title in the smaller font, a little.
    column += f'''<control type="group">
    <animation effect="slide" end="0,{TITLE_LINE}" time="0" condition="{lines_are(slot, 2)}">Conditional</animation>
    <animation effect="slide" end="0,{2 * SMALL_TITLE_LINE - TITLE_LINE}" time="0" condition="{lines_are(slot, 'small')}">Conditional</animation>
{indent(details, 4)}</control>
'''
    out += f'''<control type="group">
    <animation effect="slide" end="0,-{TITLE_LINE // 2}" time="0" condition="{lines_are(slot, 2)}">Conditional</animation>
{indent(column, 4)}</control>
'''
    out += label(POSTER_LEFT, 994, 600, 50, "Jelly[COLOR FFAA5CC3]ELEC[/COLOR]", "JE_Brand", MUTED)
    return out


def fanart(slot):
    """One film's backdrop, full screen and slowly drifting closer, with its logo."""
    out = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <texture background="true">{prop(slot, "fanart")}</texture>
    <animation type="Conditional" condition="{FRONT.format(slot)}" reversible="false">
        <effect type="zoom" start="100" end="112" center="960,540" time="60000" tween="linear"/>
    </animation>
</control>
'''
    out += image(0, 620, 1920, 460, "jellyelec-fade-bottom.png")
    out += image(120, 730, 640, 180, prop(slot, "logo"), ' background="true"', keep=True,
                 visible=has(slot, "logo"))
    out += label(120, 800, 1400, 110, prop(slot, "title"), "JE_Title", WHITE, shadow=True,
                 visible=f"String.IsEmpty(Window.Property({slot}_logo))")
    out += label(120, 930, 1400, 44, prop(slot, "meta"), "JE_Heading", SOFT, shadow=True)
    out += label(1300, 950, 500, 50, "Jelly[COLOR FFC88BDC]ELEC[/COLOR]", "JE_Brand", SOFT, align="right", shadow=True)
    return out


def film_slot(slot):
    return f'''<control type="group">
    <visible>{FRONT.format(slot)}</visible>
{CROSSFADE}    <control type="group">
        <visible>{STYLE.format("nowshowing")}</visible>
{indent(now_showing(slot), 8)}    </control>
    <control type="group">
        <visible>{STYLE.format("fanart")}</visible>
{indent(fanart(slot), 8)}    </control>
</control>
'''


def paused():
    """The paused film's backdrop, how far in it is, and when it would end."""
    out = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <texture background="true">$INFO[Player.Art(fanart)]</texture>
    <animation type="Conditional" condition="{MODE.format("paused")}" reversible="false">
        <effect type="zoom" start="100" end="110" center="960,540" time="90000" tween="linear"/>
    </animation>
</control>
'''
    out += image(0, 540, 1920, 540, "jellyelec-fade-bottom.png")
    out += image(124, 664, 10, 30, "jellyelec-pill.png", ' border="5"', diffuse=LILAC)
    out += image(142, 664, 10, 30, "jellyelec-pill.png", ' border="5"', diffuse=LILAC)
    out += label(170, 654, 400, 50, "PAUSED", "JE_LabelBold", PALE_LILAC)
    out += image(120, 712, 600, 160, "$INFO[Player.Art(clearlogo)]", ' background="true"', keep=True,
                 visible="!String.IsEmpty(Player.Art(clearlogo))")
    out += label(120, 760, 1400, 110, "$INFO[VideoPlayer.Title]", "JE_Title", WHITE, shadow=True,
                 visible="String.IsEmpty(Player.Art(clearlogo))")
    out += f'''<control type="progress">
    <left>120</left>
    <top>900</top>
    <width>1200</width>
    <height>8</height>
    <texturebg border="4" colordiffuse="2EFFFFFF">jellyelec-pill.png</texturebg>
    <midtexture border="4" colordiffuse="{BLUE}">jellyelec-pill.png</midtexture>
    <info>Player.Progress</info>
</control>
'''
    out += label(120, 922, 600, 44, "$INFO[Window.Property(position)]", "JE_Heading", SOFT, shadow=True)
    out += label(720, 922, 600, 44, "$INFO[Window.Property(left)]  ·  $INFO[Window.Property(ends)]",
                 "JE_Heading", SOFT, align="right", shadow=True)
    out += label(1400, 922, 400, 44, "Any key to come back", "JE_Label", LIGHT, align="right", shadow=True)
    return out


def dim():
    """Almost black: the backdrop faintly, and a dim clock that moves every minute."""
    spots = "".join(
        f'    <animation effect="slide" end="{x},{y}" time="1500" tween="sine" '
        f'condition="String.IsEqual(Window.Property(spot),{number})">Conditional</animation>\n'
        for number, (x, y) in enumerate(DIM_SPOTS, start=1)
    )
    clock = label(0, 0, 1000, 120, "$INFO[System.Time]", "JE_Title", "FF7A7D8C", align="center")
    clock += label(0, 132, 1000, 44, "$INFO[VideoPlayer.Title]  ·  paused  ·  $INFO[Window.Property(left)]",
                   "JE_Heading", "FF5E6170", align="center")
    out = image(0, 0, 1920, 1080, "$INFO[Player.Art(fanart)]", ' background="true"', diffuse="24FFFFFF", scale=True)
    out += f'''<control type="group">
    <left>460</left>
    <top>440</top>
{spots}{indent(clock, 4)}</control>
'''
    return out


def clock():
    """The time and temperature, top right, over the films and the paused film."""
    return label(1220, 44, 600, 64,
                 "$INFO[Weather.Temperature,,      ]$INFO[System.Time]", "JE_Clock", TEXT,
                 align="right", shadow=True)


def group(visible, body, fade=True):
    animations = CROSSFADE if fade else ""
    return f'''<control type="group">
    <visible>{visible}</visible>
{animations}{indent(body, 4)}</control>
'''


films = film_slot("a") + film_slot("b")
body = (
    image(0, 0, 1920, 1080, "jellyelec-white.png", diffuse="FF000000")
    # Something to hold focus, so every key reaches the screensaver (and wakes it).
    + '''<control type="button" id="10">
    <left>0</left>
    <top>0</top>
    <width>1</width>
    <height>1</height>
    <texturefocus>-</texturefocus>
    <texturenofocus>-</texturenofocus>
</control>
'''
    + group(MODE.format("films"), films, fade=False)
    + group(MODE.format("paused"), paused())
    + group(MODE.format("dim"), dim())
    + group(f"[{MODE.format('films')} | {MODE.format('paused')}]", clock())
)

page = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's screensaver. Generated by tools/screensaver_xml.py; filled by
    resources/lib/screensaver.py through window properties:
      mode      films (the box is idle), paused (a film is paused) or dim (paused a while longer)
      style     nowshowing or fanart, for films
      front     a or b: which of the two film layers shows; the other is filled with the next
                film and then cross-faded to. a_title, a_poster, b_title... are each layer's.
      position, left, ends   the paused film's place, time left and when it would end
      spot      1-6: where the dim clock sits
-->
<window type="dialog">
    <defaultcontrol always="true">10</defaultcontrol>
    <animation effect="fade" start="0" end="100" time="900">WindowOpen</animation>
    <animation effect="fade" start="100" end="0" time="250">WindowClose</animation>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''

(SKIN / "jellyelec-screensaver.xml").write_text(page, encoding="utf-8")
print("Wrote jellyelec-screensaver.xml")
