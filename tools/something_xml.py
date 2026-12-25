"""Generates Something to watch (jellyelec-something.xml): choose a mood, length, era and whether
it's been seen, then three films that match.

Run from anywhere:  python3 tools/something_xml.py
"""

import pathlib

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

BLUE = "FF00A4DC"
PURPLE = "FFAA5CC3"
LILAC = "FFC88BDC"
TEXT = "FFF2F2F5"
SOFT = "FFD5D6DE"
MUTED = "FF8D90A0"
CARD = "FF1A1D28"

LEFT = 120
CHOOSING = "String.IsEqual(Window.Property(stage),choose)"
PICKED = "String.IsEqual(Window.Property(stage),results)"

# The rows of choices: (name, grouplist ID, first button ID, how many buttons, top).
ROWS = (
    ("Mood", 2100, 2101, 12, 244),
    ("Length", 2200, 2201, 4, 324),
    ("Era", 2300, 2301, 7, 404),
    ("Seen it?", 2400, 2401, 3, 484),
)
CARDS = 3
CARD_TOP, CARD_W, CARD_H, CARD_GAP = 262, 533, 384, 40
POSTER_W, POSTER_H = 220, 330


def label(left, top, width, height, text, font="JE_Label", colour=SOFT, extra=""):
    return f'''        <control type="label">
            <left>{left}</left>
            <top>{top}</top>
            <width>{width}</width>
            <height>{height}</height>
            <font>{font}</font>
            <textcolor>{colour}</textcolor>
            <label>{text}</label>
{extra}        </control>
'''


def textbox(left, top, width, height, text, font, colour):
    return f'''        <control type="textbox">
            <left>{left}</left>
            <top>{top}</top>
            <width>{width}</width>
            <height>{height}</height>
            <font>{font}</font>
            <textcolor>{colour}</textcolor>
            <label>{text}</label>
        </control>
'''


def pill(control_id, text, height=64, bold=True, visible="", extra=""):
    visible_line = f"\n                <visible>{visible}</visible>" if visible else ""
    return f'''            <control type="button" id="{control_id}">
                <width min="140" max="700">auto</width>
                <height>{height}</height>
                <textoffsetx>34</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>{"JE_LabelBold" if bold else "JE_Label"}</font>
                <textcolor>{SOFT}</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="32" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="32" colordiffuse="24FFFFFF">jellyelec-pill.png</texturenofocus>
                <label>{text}</label>{visible_line}
{extra}            </control>
'''


def choice(control_id, row_down, row_up):
    """A choice: a faint grey pill, purple once chosen, blue when focused.

    A plain button whose unfocused pill is tinted by a window property (tint_N), set by
    something_to_watch.py. Kodi follows a property in a texture's colour but not in its file
    name, so chosen and not are the same pill in two colours. Not a togglebutton: with an auto
    width, a togglebutton sizes its chosen look separately, and until it has been drawn once
    it's drawn at the widest allowed, spreading over the choices beside it.
    """
    return f'''            <control type="button" id="{control_id}">
                <width min="96" max="520">auto</width>
                <height>52</height>
                <textoffsetx>26</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_Label</font>
                <textcolor>{SOFT}</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="26" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="26" colordiffuse="$INFO[Window.Property(tint_{control_id})]">jellyelec-pill.png</texturenofocus>
                <label>$INFO[Window.Property(label_{control_id})]</label>
                <ondown>{row_down}</ondown>
                <onup>{row_up}</onup>
                <visible>!String.IsEmpty(Window.Property(label_{control_id}))</visible>
            </control>
'''


def choose_stage():
    out = (label(LEFT, 72, 1200, 28, "Something to watch", font="JE_Kicker", colour=LILAC)
           + label(LEFT, 102, 1680, 70, "What are you in the mood for?", font="JE_Headline", colour="FFFFFFFF")
           + label(LEFT, 176, 1680, 34, "Pick as much or as little as you like. A row left alone means anything goes.",
                   colour=MUTED))
    ids = [row[1] for row in ROWS] + [600]
    for index, (name, group_id, first, count, top) in enumerate(ROWS):
        up = ids[index - 1] if index else group_id
        down = ids[index + 1]
        out += label(LEFT, top, 170, 52, name, font="JE_LabelBold", colour=SOFT,
                     extra="            <aligny>center</aligny>\n")
        out += f'''        <control type="grouplist" id="{group_id}">
            <left>{LEFT + 180}</left>
            <top>{top}</top>
            <width>{1920 - LEFT - 180 - LEFT}</width>
            <height>52</height>
            <orientation>horizontal</orientation>
            <itemgap>12</itemgap>
            <scrolltime tween="cubic" easing="out">220</scrolltime>
            <onup>{up}</onup>
            <ondown>{down}</ondown>
'''
        out += "".join(choice(first + i, down, up) for i in range(count))
        out += "        </control>\n"
    out += f'''        <control type="grouplist" id="600">
            <left>{LEFT}</left>
            <top>584</top>
            <width>1680</width>
            <height>68</height>
            <orientation>horizontal</orientation>
            <itemgap>18</itemgap>
            <onup>{ROWS[-1][1]}</onup>
''' + pill(601, "Find three films", height=68) \
        + pill(602, "Same as last time", height=68, visible="!String.IsEmpty(Window.Property(has_last))") \
        + pill(603, "Surprise me", height=68) + "        </control>\n"
    out += label(LEFT, 672, 1680, 34, "$INFO[Window.Property(match_count)]", colour=MUTED)
    out += label(1100, 1026, 700, 32, "OK  Choose or clear      Back  Home", font="JE_Small", colour=MUTED,
                 extra="            <align>right</align>\n")
    return f'''        <control type="group">
            <visible>{CHOOSING}</visible>
{out}        </control>
'''


def card(number):
    x = LEFT + (number - 1) * (CARD_W + CARD_GAP)
    text_x = x + 18 + POSTER_W + 22
    text_w = x + CARD_W - 18 - text_x
    play, details = 3000 + number * 10 + 1, 3000 + number * 10 + 2
    left_of_play = 3000 + (number - 1) * 10 + 2 if number > 1 else play
    right_of_details = 3000 + (number + 1) * 10 + 1 if number < CARDS else details
    focused = f"[Control.HasFocus({play}) | Control.HasFocus({details})]"
    shown = f"!String.IsEmpty(Window.Property(r{number}_title))"

    def button(control_id, text, left, width, onleft, onright):
        return f'''            <control type="button" id="{control_id}">
                <left>{left}</left>
                <top>{CARD_TOP + 18 + POSTER_H - 50}</top>
                <width>{width}</width>
                <height>50</height>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>{SOFT}</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="25" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="25" colordiffuse="1FFFFFFF">jellyelec-pill.png</texturenofocus>
                <label>{text}</label>
                <onleft>{onleft}</onleft>
                <onright>{onright}</onright>
                <onup>{play}</onup>
                <ondown>3100</ondown>
            </control>
'''

    return f'''        <control type="group">
            <visible>{shown}</visible>
            <control type="image">
                <left>{x}</left>
                <top>{CARD_TOP}</top>
                <width>{CARD_W}</width>
                <height>{CARD_H}</height>
                <texture border="24" colordiffuse="{CARD}">jellyelec-pill.png</texture>
            </control>
            <control type="image">
                <left>{x - 6}</left>
                <top>{CARD_TOP - 6}</top>
                <width>{CARD_W + 12}</width>
                <height>{CARD_H + 12}</height>
                <texture border="18">jellyelec-ring.png</texture>
                <colordiffuse>{PURPLE}</colordiffuse>
                <visible>{focused}</visible>
            </control>
            <control type="image">
                <left>{x + 18}</left>
                <top>{CARD_TOP + 18}</top>
                <width>{POSTER_W}</width>
                <height>{POSTER_H}</height>
                <colordiffuse>1FFFFFFF</colordiffuse>
                <texture diffuse="jellyelec-mask-poster.png">jellyelec-white.png</texture>
            </control>
            <control type="image">
                <left>{x + 18}</left>
                <top>{CARD_TOP + 18}</top>
                <width>{POSTER_W}</width>
                <height>{POSTER_H}</height>
                <aspectratio>scale</aspectratio>
                <fadetime>200</fadetime>
                <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(r{number}_poster)]</texture>
            </control>
''' + textbox(text_x, CARD_TOP + 14, text_w, 82, f"$INFO[Window.Property(r{number}_title)]", "JE_TitleSmall", TEXT) \
        + textbox(text_x, CARD_TOP + 100, text_w, 82, f"$INFO[Window.Property(r{number}_meta)]", "JE_Small", MUTED) \
        + textbox(text_x, CARD_TOP + 188, text_w, 82, f"$INFO[Window.Property(r{number}_plot)]", "JE_Small", SOFT) \
        + button(play, "Play", text_x, 110, left_of_play, details) \
        + button(details, "Details", text_x + 122, 130, play, right_of_details) \
        + "        </control>\n"


def chip(number):
    return f'''            <control type="button">
                <width min="40" max="500">auto</width>
                <height>40</height>
                <textoffsetx>16</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_Small</font>
                <enable>false</enable>
                <disabledcolor>FFE2CBEA</disabledcolor>
                <texturenofocus border="20" colordiffuse="38AA5CC3">jellyelec-pill.png</texturenofocus>
                <texturefocus border="20" colordiffuse="38AA5CC3">jellyelec-pill.png</texturefocus>
                <label>$INFO[Window.Property(chip_{number})]</label>
                <visible>!String.IsEmpty(Window.Property(chip_{number}))</visible>
            </control>
'''


def results_stage():
    out = (label(LEFT, 72, 1200, 28, "Something to watch", font="JE_Kicker", colour=LILAC)
           + label(LEFT, 102, 1680, 70, "$INFO[Window.Property(results_heading)]", font="JE_Headline", colour="FFFFFFFF"))
    out += f'''        <control type="grouplist">
            <left>{LEFT}</left>
            <top>182</top>
            <width>1680</width>
            <height>40</height>
            <orientation>horizontal</orientation>
            <itemgap>10</itemgap>
''' + "".join(chip(i) for i in range(1, 11)) + f'''            <control type="label">
                <width max="600">auto</width>
                <height>40</height>
                <aligny>center</aligny>
                <font>JE_Small</font>
                <textcolor>{MUTED}</textcolor>
                <label>$INFO[Window.Property(match_line)]</label>
            </control>
        </control>
'''
    out += "".join(card(n) for n in range(1, CARDS + 1))
    out += f'''        <control type="grouplist" id="3100">
            <left>{LEFT}</left>
            <top>{CARD_TOP + CARD_H + 44}</top>
            <width>1680</width>
            <height>64</height>
            <orientation>horizontal</orientation>
            <itemgap>18</itemgap>
            <onup>3011</onup>
''' + pill(3101, "Three more", visible="!String.IsEmpty(Window.Property(more))") \
        + pill(3102, "Change the mood") + "        </control>\n"
    out += label(1100, 1026, 700, 32, "OK  Play      Back  Change the mood", font="JE_Small", colour=MUTED,
                 extra="            <align>right</align>\n")
    return f'''        <control type="group">
            <visible>{PICKED}</visible>
{out}        </control>
'''


page = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's Something to watch, from the home screen's top bar. Generated by
    tools/something_xml.py. Control IDs here must match the constants in
    resources/lib/something_to_watch.py:
      2100-2400  the rows of choices (buttons 2101-2112 mood, 2201-2204 length,
                 2301-2307 era, 2401-2403 seen it)
      600        601 Find three films, 602 Same as last time, 603 Surprise me
      3011-3032  each pick's Play (3n1) and Details (3n2)
      3100       3101 Three more, 3102 Change the mood
    Everything else is filled by something_to_watch.py through window properties; "stage" says which half
    shows (choose, or results).
-->
<window>
    <defaultcontrol always="true">2200</defaultcontrol>
    <backgroundcolor>0xFF0B0C11</backgroundcolor>
    <controls>
{choose_stage()}{results_stage()}    </controls>
</window>
'''

(SKIN / "jellyelec-something.xml").write_text(page, encoding="utf-8")
print("Wrote jellyelec-something.xml")
