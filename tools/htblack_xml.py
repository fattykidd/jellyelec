"""Generates the HT Black look's screens (htblack-*.xml), beside Classic's in the same folder
so they share its textures. So far: the home screen (htblack-home.xml) and the library grid
(htblack-library.xml).

The home screen's rows are Classic's own (the stack of rows in jellyelec-home.xml), copied
in with their headings restyled, so both looks fill and move through them the same way.

Run from anywhere:  python3 tools/htblack_xml.py
"""

import pathlib
import re

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

BLUE = "FF00A4DC"
LILAC = "FFC88BDC"
WHITE = "FFFFFFFF"
TEXT = "FFF2F2F5"
SOFT = "FFD5D6DE"
LIGHT = "FFB7B9C6"
MUTED = "FF8D90A0"

MENU_VIEW = "!String.IsEqual(Window.Property(view),rows)"
ROWS_VIEW = "String.IsEqual(Window.Property(view),rows)"
EXTRA = "String.IsEqual(ListItem.Property(extra),true)"
FIRST_EXTRA = "String.IsEqual(ListItem.Property(first_extra),true)"

MENU_W = 560
MENU_ROW = 76
EXTRA_ROW = 60

# Where the rows sit in the rows view: two in sight, under the library's name.
ROWS_TOP, ROWS_HEIGHT = 120, 700


def classic_rows():
    """Classic's stack of rows (grouplist 150), adapted: two rows in view, Left to the menu,
    Up from the first row going nowhere, headings in HT Black's capitals."""
    page = (SKIN / "jellyelec-home.xml").read_text(encoding="utf-8")
    start = page.index('<control type="grouplist" id="150">')
    depth, index = 0, start
    for match in re.finditer(r"<control\b|</control>", page[start:]):
        depth += 1 if match.group().startswith("<control") else -1
        if depth == 0:
            index = start + match.end()
            break
    block = page[start:index]
    block = re.sub(r"<top>730</top>(\s*)<width>1920</width>(\s*)<height>350</height>",
                   rf"<top>{ROWS_TOP}</top>\1<width>1920</width>\2<height>{ROWS_HEIGHT}</height>", block, count=1)
    block = re.sub(r"\s*<onup>131</onup>", "", block)
    block = re.sub(r'(<control type="list" id="2\d0">|<control type="list" id="205">)',
                   r"\1\n                    <onleft>300</onleft>", block)
    # The headings: HT Black's lilac capitals.
    block = re.sub(r"<font>JE_Heading</font>(\s*)<textcolor>FFF2F2F5</textcolor>(\s*)<label>([^<$]+)</label>",
                   lambda m: f"<font>JE_LabelBold</font>{m.group(1)}<textcolor>{LILAC}</textcolor>"
                             f"{m.group(2)}<label>{m.group(3).upper()}</label>", block)
    block = block.replace("<left>96</left>", "<left>80</left>").replace("<left>84</left>", "<left>68</left>")
    return block


def menu_item(focused):
    """One entry in the menu: a library in big thin capitals, or (smaller) one of the extras."""
    bar = f'''                <control type="image">
                    <left>0</left>
                    <top>4</top>
                    <width>{MENU_W - 40}</width>
                    <height>{MENU_ROW - 8}</height>
                    <texture colordiffuse="D900A4DC">jellyelec-white.png</texture>
                    <visible>Control.HasFocus(300) + !{EXTRA}</visible>
                </control>
                <control type="image">
                    <left>0</left>
                    <top>4</top>
                    <width>{MENU_W - 40}</width>
                    <height>{EXTRA_ROW - 8}</height>
                    <texture colordiffuse="D900A4DC">jellyelec-white.png</texture>
                    <visible>Control.HasFocus(300) + {EXTRA}</visible>
                </control>
''' if focused else ""
    colour = WHITE if focused else SOFT
    return f'''{bar}                <control type="label">
                    <left>80</left>
                    <top>4</top>
                    <width>{MENU_W - 140}</width>
                    <height>{MENU_ROW - 8}</height>
                    <aligny>center</aligny>
                    <font>JE_Menu</font>
                    <textcolor>{colour}</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>!{EXTRA}</visible>
                </control>
                <control type="label">
                    <left>80</left>
                    <top>4</top>
                    <width>{MENU_W - 140}</width>
                    <height>{EXTRA_ROW - 8}</height>
                    <aligny>center</aligny>
                    <font>JE_MenuSmall</font>
                    <textcolor>{WHITE if focused else LIGHT}</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>{EXTRA}</visible>
                </control>
'''


def menu_list():
    # Kodi gives every item in a list the same size, so the extras come as a second layout:
    # a list can have conditional layouts, chosen per item.
    return f'''        <control type="list" id="300">
            <left>0</left>
            <top>64</top>
            <width>{MENU_W}</width>
            <height>820</height>
            <orientation>vertical</orientation>
            <onright>150</onright>
            <scrolltime tween="cubic" easing="out">200</scrolltime>
            <!-- Conditional layouts first: Kodi uses the first whose condition holds. -->
            <itemlayout width="{MENU_W}" height="{EXTRA_ROW + 28}" condition="{FIRST_EXTRA}">
                <control type="image">
                    <left>80</left>
                    <top>13</top>
                    <width>{MENU_W - 200}</width>
                    <height>1</height>
                    <texture colordiffuse="2EFFFFFF">jellyelec-white.png</texture>
                </control>
                <control type="group">
                    <top>28</top>
{indent(menu_item(False), 4)}                </control>
            </itemlayout>
            <itemlayout width="{MENU_W}" height="{EXTRA_ROW}" condition="{EXTRA}">
{menu_item(False)}            </itemlayout>
            <itemlayout width="{MENU_W}" height="{MENU_ROW}">
{menu_item(False)}            </itemlayout>
            <focusedlayout width="{MENU_W}" height="{EXTRA_ROW + 28}" condition="{FIRST_EXTRA}">
                <control type="image">
                    <left>80</left>
                    <top>13</top>
                    <width>{MENU_W - 200}</width>
                    <height>1</height>
                    <texture colordiffuse="2EFFFFFF">jellyelec-white.png</texture>
                </control>
                <control type="group">
                    <top>28</top>
{indent(menu_item(True), 4)}                </control>
            </focusedlayout>
            <focusedlayout width="{MENU_W}" height="{EXTRA_ROW}" condition="{EXTRA}">
{menu_item(True)}            </focusedlayout>
            <focusedlayout width="{MENU_W}" height="{MENU_ROW}">
{menu_item(True)}            </focusedlayout>
        </control>
'''


def indent(text, spaces):
    pad = " " * spaces
    return "".join(pad + line + "\n" if line else "\n" for line in text.splitlines())


def label(left, top, width, height, text, font, colour, align="left", visible=None, shadow=True):
    lines = ['<control type="label">', f"    <left>{left}</left>", f"    <top>{top}</top>",
             f"    <width>{width}</width>", f"    <height>{height}</height>", f"    <align>{align}</align>",
             "    <aligny>center</aligny>", f"    <font>{font}</font>", f"    <textcolor>{colour}</textcolor>"]
    if shadow:
        lines.append("    <shadowcolor>B3000000</shadowcolor>")
    lines.append(f"    <label>{text}</label>")
    if visible:
        lines.append(f"    <visible>{visible}</visible>")
    lines.append("</control>")
    return "\n".join(lines) + "\n"


def home():
    fanart = '''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <fadetime>500</fadetime>
    <texture background="true">$INFO[Window.Property(spot_backdrop)]</texture>
    <animation effect="fade" start="100" end="0" time="300" condition="!String.IsEmpty(Window.Property(spot_changing))">Conditional</animation>
</control>
'''
    menu_view = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{MENU_W}</width>
    <height>1080</height>
    <texture colordiffuse="9E07080C">jellyelec-white.png</texture>
</control>
''' + menu_list()
    menu_view += label(80, 960, 460, 44,
                       "$INFO[Weather.Temperature,,  ·  ]$INFO[System.Time]", "JE_LightLarge", SOFT)
    menu_view += label(80, 1004, 300, 36, "Jelly[COLOR FFAA5CC3]ELEC[/COLOR]", "JE_LabelBold", MUTED)
    # The title in the corner, for Play.
    # The title's poster, as tall as its name, details and PLAY line beside it.
    corner = ('''<control type="image">
    <left>1724</left>
    <top>840</top>
    <width>100</width>
    <height>150</height>
    <aspectratio>scale</aspectratio>
    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(spot_poster)]</texture>
</control>
'''
              + label(876, 840, 824, 52, "$INFO[Window.Property(spot_name)]", "JE_LightLarge", WHITE, align="right")
              + label(876, 894, 824, 36, "$INFO[Window.Property(spot_meta)]", "JE_Light", SOFT, align="right")
              + label(876, 946, 824, 40, "[B]PLAY[/B]  to watch", "JE_Label", WHITE, align="right"))
    # Shade under the hint and the corner's title, so they read over bright fanart.
    menu_view = ('''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>260</height>
    <texture flipy="true">jellyelec-fade-bottom.png</texture>
    <colordiffuse>B3FFFFFF</colordiffuse>
</control>
<control type="image">
    <left>0</left>
    <top>640</top>
    <width>1920</width>
    <height>440</height>
    <texture>jellyelec-fade-bottom.png</texture>
    <colordiffuse>E6FFFFFF</colordiffuse>
</control>
''' + menu_view)
    menu_view += f'''<control type="group">
    <visible>!String.IsEmpty(Window.Property(spot_name)) + String.IsEqual(Container(300).ListItem.Property(kind),library) + Control.HasFocus(300)</visible>
{indent(corner, 4)}</control>
'''
    menu_view += label(1000, 48, 824, 36,
                       "OK  Open     RIGHT  Rows     PLAY  Play the title shown", "JE_Light", SOFT, align="right",
                       visible="Control.HasFocus(300) + String.IsEqual(Container(300).ListItem.Property(kind),library)")

    rows_view = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="A807080C">jellyelec-white.png</texture>
</control>
'''
    rows_view += label(80, 40, 1200, 64, "$INFO[Window.Property(library_title)]", "JE_Menu", WHITE)
    rows_view += label(1000, 52, 824, 40, "LEFT  Back to the menu", "JE_Light", LIGHT, align="right")
    details = (label(80, 836, 1700, 48, "$INFO[Window.Property(spot_name)]$INFO[Window.Property(spot_episode),  ·  ,]",
                     "JE_LightLarge", WHITE)
               + label(80, 886, 1700, 34, "$INFO[Window.Property(spot_meta)]", "JE_LabelBold", MUTED)
               + '''<control type="textbox">
    <left>80</left>
    <top>928</top>
    <width>1500</width>
    <height>82</height>
    <font>JE_Light</font>
    <textcolor>FFD5D6DE</textcolor>
    <label>$INFO[Window.Property(spot_plot)]</label>
</control>
''')
    rows_view += details

    body = ('''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="FF07080C">jellyelec-white.png</texture>
</control>
''' + fanart
            # The menu stays in the window while the rows show, faded out: hidden, it couldn't
            # take focus, and Left from the rows has to reach it.
            + f'''<control type="group">
    <animation effect="fade" start="100" end="0" time="150" condition="{ROWS_VIEW}">Conditional</animation>
{indent(menu_view, 4)}</control>
<control type="group">
    <visible>{ROWS_VIEW}</visible>
    <animation effect="fade" time="200">Visible</animation>
    <animation effect="fade" time="150">Hidden</animation>
{indent(rows_view, 4)}</control>
''')
    # The rows stay in the window (a hidden list can't take focus, and Right needs to reach
    # them from the menu), faded out until the rows view shows.
    rows = classic_rows()
    rows = rows.replace('<control type="grouplist" id="150">',
                        '<control type="grouplist" id="150">\n            <onleft>300</onleft>\n'
                        f'            <animation effect="fade" start="100" end="0" time="150" condition="{MENU_VIEW}">'
                        'Conditional</animation>', 1)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's home screen, HT Black look. Generated by tools/htblack_xml.py; run by
    resources/lib/ht_home.py, which builds on home.py.
      300   the menu: libraries, then Something to watch, Search and Settings (kind, extra,
            first_extra on each entry)
      150   the rows (Classic's, from jellyelec-home.xml), with their IDs: 200, 205, 210,
            220, 230
    view (menu or rows) says which shows; spot_* are the title shown (home.py, ht_home.py).
-->
<window>
    <defaultcontrol always="true">300</defaultcontrol>
    <backgroundcolor>0xFF07080C</backgroundcolor>
    <controls>
{indent(body, 8)}        {rows}
    </controls>
</window>
'''


# The library grid ------------------------------------------------------------------------

PANEL_W = 560
GRID_LEFT, GRID_TOP = 590, 64
TILE_W, TILE_H = 210, 344          # six to a row; three rows in view
POSTER_W, POSTER_H = 190, 285
FOCUSED = "Container(500).ListItem"


def poster_tile(focused):
    """One tile: the rounded poster (a blue ring on focus), its name under it, and for a
    collection showing a movie's borrowed poster, the collection's own name over it."""
    ring = f'''<control type="image">
    <left>2</left>
    <top>2</top>
    <width>{POSTER_W + 16}</width>
    <height>{POSTER_H + 16}</height>
    <texture border="18">jellyelec-ring.png</texture>
    <colordiffuse>{BLUE}</colordiffuse>
</control>
''' if focused else ""
    poster = f'''<control type="image">
    <left>10</left>
    <top>10</top>
    <width>{POSTER_W}</width>
    <height>{POSTER_H}</height>
    <aspectratio>scale</aspectratio>
{"" if focused else "    <colordiffuse>D9FFFFFF</colordiffuse>\n"}    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
</control>
<control type="group">
    <visible>String.IsEqual(ListItem.Property(borrowed_poster),true)</visible>
    <control type="image">
        <left>10</left>
        <top>10</top>
        <width>{POSTER_W}</width>
        <height>{POSTER_H}</height>
        <texture diffuse="jellyelec-mask-poster.png">jellyelec-fade-bottom.png</texture>
    </control>
    <control type="label">
        <left>20</left>
        <top>178</top>
        <width>{POSTER_W - 20}</width>
        <height>24</height>
        <align>center</align>
        <font>JE_Kicker</font>
        <textcolor>{LILAC}</textcolor>
        <label>COLLECTION</label>
    </control>
    <control type="textbox">
        <left>18</left>
        <top>202</top>
        <width>{POSTER_W - 16}</width>
        <height>86</height>
        <align>center</align>
        <font>JE_TitleSmall</font>
        <textcolor>{WHITE}</textcolor>
        <label>$INFO[ListItem.Label]</label>
    </control>
</control>
'''
    name = label(10, POSTER_H + 18, POSTER_W, 30, "$INFO[ListItem.Label]", "JE_Small",
                 WHITE if focused else LIGHT, shadow=False)
    return ring + poster + name


def library():
    panel = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{PANEL_W}</width>
    <height>1080</height>
    <texture colordiffuse="8C07080C">jellyelec-white.png</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{PANEL_W}</width>
    <height>316</height>
    <aspectratio>scale</aspectratio>
    <fadetime>300</fadetime>
    <texture background="true">$INFO[{FOCUSED}.Art(fanart)]</texture>
</control>
'''
    panel += label(40, 346, PANEL_W - 80, 56, f"$INFO[{FOCUSED}.Label]", "JE_Menu", WHITE)
    panel += label(40, 408, PANEL_W - 80, 30, f"$INFO[{FOCUSED}.Property(genres)]", "JE_Kicker", LILAC)
    # The details, then Ends at on its own line: together they're too long for the panel.
    panel += label(40, 444, PANEL_W - 80, 36, f"$INFO[{FOCUSED}.Property(meta)]", "JE_Light", LIGHT, shadow=False)
    panel += label(40, 482, PANEL_W - 80, 36, "$INFO[Window.Property(focused_ends)]", "JE_Light", LIGHT,
                   shadow=False)
    panel += f'''<control type="textbox">
    <left>40</left>
    <top>536</top>
    <width>{PANEL_W - 80}</width>
    <height>420</height>
    <font>JE_Light</font>
    <textcolor>{SOFT}</textcolor>
    <!-- A plot too long for the box scrolls up slowly once focus has rested on the title for
         six seconds, waits at the end, then starts again from the top. -->
    <autoscroll delay="6000" time="2500" repeat="4000">true</autoscroll>
    <label>$INFO[{FOCUSED}.Plot]</label>
</control>
'''
    # The resolution and audio, as text or badges (Settings > Media details): one is empty.
    panel += label(40, 988, PANEL_W - 80, 40, "$INFO[Window.Property(focused_media)]", "JE_LabelBold", SOFT,
                   shadow=False)
    badges = "".join(f'''    <control type="button">
        <width min="44" max="420">auto</width>
        <height>36</height>
        <textoffsetx>12</textoffsetx>
        <align>center</align>
        <aligny>center</aligny>
        <font>JE_Kicker</font>
        <textcolor>{TEXT}</textcolor>
        <disabledcolor>{TEXT}</disabledcolor>
        <texturenofocus border="10" colordiffuse="99F2F2F5">jellyelec-badge.png</texturenofocus>
        <texturefocus border="10" colordiffuse="99F2F2F5">jellyelec-badge.png</texturefocus>
        <enable>false</enable>
        <label>$INFO[Window.Property(focused_badge_{n})]</label>
        <visible>!String.IsEmpty(Window.Property(focused_badge_{n}))</visible>
    </control>
''' for n in range(1, 5))
    panel += f'''<control type="grouplist">
    <left>40</left>
    <top>990</top>
    <width>{PANEL_W - 80}</width>
    <height>36</height>
    <orientation>horizontal</orientation>
    <itemgap>10</itemgap>
{badges}</control>
'''
    panel = f'''<control type="group">
    <visible>!String.IsEmpty({FOCUSED}.Label)</visible>
{indent(panel, 4)}</control>
'''

    grid_w = TILE_W * 6
    right = GRID_LEFT + grid_w - 20
    top_line = (label(GRID_LEFT + 10, 12, 560, 44,
                      "$INFO[Window.Property(library_caps)]$INFO[Window.Property(library_choices),  ·  ,]",
                      "JE_Light", MUTED)
                + label(right - 700, 12, 700, 44,
                        "$INFO[Window.Property(filters_hint)]"
                        "$INFO[Container(500).CurrentItem]$INFO[Window.Property(item_count), / ,]",
                        "JE_Light", MUTED, align="right"))

    body = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <fadetime>400</fadetime>
    <texture background="true">$INFO[{FOCUSED}.Art(fanart)]</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="DB07080C">jellyelec-white.png</texture>
</control>
''' + panel + top_line + f'''<!-- Left of the grid's first column: library.py opens the filter menu when this gets focus
     (only for a whole library's grid; otherwise focus goes straight back) -->
<control type="button" id="501">
    <left>{PANEL_W}</left>
    <top>{GRID_TOP}</top>
    <width>1</width>
    <height>1</height>
    <texturefocus>-</texturefocus>
    <texturenofocus>-</texturenofocus>
    <onright>500</onright>
</control>
''' + label(GRID_LEFT + 10, 400, 1200, 50, "Nothing matches these filters. Press Left to change them.",
               "JE_Light", LIGHT, visible="!String.IsEmpty(Window.Property(nothing_matches))") + f'''<control type="panel" id="500">
    <left>{GRID_LEFT}</left>
    <top>{GRID_TOP}</top>
    <width>{grid_w}</width>
    <height>{1080 - GRID_TOP}</height>
    <onleft>501</onleft>
    <orientation>vertical</orientation>
    <scrolltime tween="cubic" easing="out">240</scrolltime>
    <itemlayout width="{TILE_W}" height="{TILE_H}">
{indent(poster_tile(False), 8)}    </itemlayout>
    <focusedlayout width="{TILE_W}" height="{TILE_H}">
{indent(poster_tile(True), 8)}    </focusedlayout>
</control>
'''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's library grid, HT Black look: the focused title's fanart, name, genres, details
    and plot in a panel on the left; a wall of posters on the right. Generated by
    tools/htblack_xml.py; run by resources/lib/library.py, as Classic's is.
      500  poster grid
      501  left of the grid: opens the filter menu
-->
<window>
    <defaultcontrol always="true">500</defaultcontrol>
    <backgroundcolor>0xFF07080C</backgroundcolor>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''


(SKIN / "htblack-home.xml").write_text(home(), encoding="utf-8")
(SKIN / "htblack-library.xml").write_text(library(), encoding="utf-8")
print("Wrote htblack-home.xml and htblack-library.xml")
