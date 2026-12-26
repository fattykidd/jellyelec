"""Generates the HT Black look's screens (htblack-*.xml), beside Classic's in the same folder
so they share its textures. So far: the home screen (htblack-home.xml), the library grid
(htblack-library.xml), the detail page (htblack-detail.xml), a show's seasons and episodes
(htblack-episodes.xml), Search (htblack-search.xml, restyled from Classic's) and Help
(htblack-help.xml).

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
PANEL_VIEW = "String.IsEqual(Window.Property(view),panel)"
PANEL_W = 460
ROWS_VIEW = "String.IsEqual(Window.Property(view),rows)"
EXTRA = "String.IsEqual(ListItem.Property(extra),true)"
FIRST_EXTRA = "String.IsEqual(ListItem.Property(first_extra),true)"

MENU_W = 560
MENU_ROW = 76
EXTRA_ROW = 60

# Where the rows sit in the rows view: two in sight, under the library's name.
ROWS_TOP, ROWS_HEIGHT = 120, 730


def classic_control(file_name, opening_tag):
    """One control from a Classic screen, everything inside it included."""
    page = (SKIN / file_name).read_text(encoding="utf-8")
    start = page.index(opening_tag)
    depth = 0
    for match in re.finditer(r"<control\b|</control>", page[start:]):
        depth += 1 if match.group().startswith("<control") else -1
        if depth == 0:
            return page[start:start + match.end()]
    raise ValueError(f"{opening_tag} isn't closed in {file_name}")


def wrap_left(block, list_ids):
    """Left from a row's first title goes round to its last, as Right from the last goes round
    to the first: Back is the way out of the rows. (Control.Move wraps.)"""
    return re.sub(rf'<control type="list" id="({list_ids})">',
                  r'<control type="list" id="\1">\n                    <onleft>Control.Move(\1,-1)</onleft>', block)


def ht_headings(block):
    """Classic's row headings in HT Black's lilac capitals."""
    return re.sub(r"<font>JE_Heading</font>(\s*)<textcolor>FFF2F2F5</textcolor>(\s*)<label>([^<$]+)</label>",
                  lambda m: f"<font>JE_LabelBold</font>{m.group(1)}<textcolor>{LILAC}</textcolor>"
                            f"{m.group(2)}<label>{m.group(3).upper()}</label>", block)


def classic_rows():
    """Classic's stack of rows (grouplist 150), adapted: two rows in view, Left going round
    a row (Back is the way out), Up from the first row to the Spotlight, headings in HT Black's capitals."""
    block = classic_control("jellyelec-home.xml", '<control type="grouplist" id="150">')
    block = re.sub(r"<top>730</top>(\s*)<width>1920</width>(\s*)<height>350</height>",
                   rf"<top>{ROWS_TOP}</top>\1<width>1920</width>\2<height>{ROWS_HEIGHT}</height>", block, count=1)
    block = wrap_left(block, r"2\d[05]")
    block = ht_headings(block)
    block = block.replace("<left>96</left>", "<left>80</left>").replace("<left>84</left>", "<left>68</left>")
    return block


def menu_item(focused):
    """One entry in the menu: a library in big thin capitals, or (smaller) one of the extras."""
    # The focused entry: HT Black's focus (a dark fill in a thin blue ring, the name in blue),
    # running in from off the left edge, so only its right end is rounded.
    bar = f'''                <control type="image">
                    <left>-40</left>
                    <top>4</top>
                    <width>{MENU_W}</width>
                    <height>{MENU_ROW - 8}</height>
                    <texture border="32">jellyelec-focus-pill.png</texture>
                    <visible>Control.HasFocus(300) + !{EXTRA}</visible>
                </control>
                <control type="image">
                    <left>-40</left>
                    <top>4</top>
                    <width>{MENU_W}</width>
                    <height>{EXTRA_ROW - 8}</height>
                    <texture border="26">jellyelec-focus-pill-small.png</texture>
                    <visible>Control.HasFocus(300) + {EXTRA}</visible>
                </control>
''' if focused else ""
    colour = BLUE if focused else SOFT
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
                    <textcolor>{BLUE if focused else LIGHT}</textcolor>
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
            <!-- Right: the Spotlight's Play when there's a Spotlight, otherwise the rows -->
            <onright condition="!String.IsEmpty(Window.Property(row_spot))">131</onright>
            <onright condition="String.IsEmpty(Window.Property(row_spot))">150</onright>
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


def spotlight_row():
    """The first of the rows: the spotlight's film (ht_home.py's row_spot_* properties), with
    Play and Details (Classic's spotlight buttons, 131 and 132). Left on Play and Right on
    Details step through the spotlight's films; Up goes to Need a suggestion?."""
    button = '''<control type="button" id="{cid}">
    <width min="150" max="520">auto</width>
    <height>56</height>
    <textoffsetx>30</textoffsetx>
    <align>center</align>
    <aligny>center</aligny>
    <font>JE_Label</font>
    <textcolor>{soft}</textcolor>
    <focusedcolor>{blue}</focusedcolor>
    <texturenofocus border="28" colordiffuse="17FFFFFF">jellyelec-pill.png</texturenofocus>
    <texturefocus border="28">jellyelec-focus-pill.png</texturefocus>
    <label>{text}</label>{moves}
    <onup>140</onup>
    <ondown>200</ondown>
</control>
'''
    buttons = (button.format(cid=131, soft=SOFT, blue=BLUE, text="$INFO[Window.Property(row_spot_play)]",
                             moves="\n    <onright>132</onright>")
               + button.format(cid=132, soft=SOFT, blue=BLUE, text="Details", moves="\n    <onleft>131</onleft>"))
    body = (label(80, 0, 900, 40, "SPOTLIGHT", "JE_LabelBold", LILAC, shadow=False)
            + label(1000, 0, 824, 40, "$INFO[Window.Property(row_spot_count)]", "JE_Light", MUTED, align="right",
                    shadow=False)
            + '''<control type="image">
    <left>80</left>
    <top>56</top>
    <width>200</width>
    <height>300</height>
    <aspectratio>scale</aspectratio>
    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(row_spot_poster)]</texture>
</control>
'''
            + label(312, 52, 1510, 56, "$INFO[Window.Property(row_spot_name)]", "JE_Menu", WHITE)
            + label(312, 110, 1510, 36, "$INFO[Window.Property(row_spot_meta)]", "JE_Light", LIGHT)
            + '''<control type="textbox">
    <left>312</left>
    <top>152</top>
    <width>1400</width>
    <height>128</height>
    <font>JE_Light</font>
    <textcolor>FFD5D6DE</textcolor>
    <autoscroll delay="6000" time="2500" repeat="4000">true</autoscroll>
    <label>$INFO[Window.Property(row_spot_plot)]</label>
</control>
<control type="grouplist">
    <left>312</left>
    <top>296</top>
    <width>800</width>
    <height>56</height>
    <orientation>horizontal</orientation>
    <itemgap>14</itemgap>
''' + indent(buttons, 4) + "</control>\n")
    return f'''<!-- The Spotlight (ht_home.py): the film the fanart showed, with Play and Details -->
<control type="group">
    <width>1920</width>
    <height>380</height>
    <visible>!String.IsEmpty(Window.Property(row_spot))</visible>
{indent(body, 4)}</control>
'''


def suggestion_button():
    """Need a suggestion? (Classic's Something to watch button, 140): top right of a film
    library's rows, Up from the Spotlight."""
    return f'''<control type="button" id="140">
    <left>1484</left>
    <top>44</top>
    <width>340</width>
    <height>56</height>
    <align>center</align>
    <aligny>center</aligny>
    <font>JE_Label</font>
    <textcolor>{SOFT}</textcolor>
    <focusedcolor>{BLUE}</focusedcolor>
    <texturenofocus border="28" colordiffuse="17FFFFFF">jellyelec-pill.png</texturenofocus>
    <texturefocus border="32">jellyelec-focus-pill.png</texturefocus>
    <label>Need a suggestion?</label>
    <ondown>131</ondown>
    <visible>{ROWS_VIEW} + !String.IsEmpty(Window.Property(suggest))</visible>
</control>
'''


def side_panel():
    """Left from the menu: Settings, the weather (its icon and the temperature now) and Help,
    in a panel over the menu. It can take focus while hidden (ht_home.py moves focus there,
    then the view shows it)."""
    item = lambda focused: f'''<control type="image">
    <left>-40</left>
    <top>6</top>
    <width>{PANEL_W - 32 + 40}</width>
    <height>64</height>
    <texture border="32">jellyelec-focus-pill.png</texture>
    <visible>{"Control.HasFocus(320)" if focused else "false"}</visible>
</control>
<control type="label">
    <left>56</left>
    <top>6</top>
    <width>300</width>
    <height>64</height>
    <aligny>center</aligny>
    <font>JE_MenuSmall</font>
    <textcolor>{BLUE if focused else SOFT}</textcolor>
    <label>$INFO[ListItem.Label]</label>
</control>
<control type="image">
    <left>{PANEL_W - 160}</left>
    <top>20</top>
    <width>36</width>
    <height>36</height>
    <texture>$INFO[Window.Property(weather_icon)]</texture>
    <visible>String.IsEqual(ListItem.Property(kind),weather)</visible>
</control>
<control type="label">
    <left>{PANEL_W - 120}</left>
    <top>6</top>
    <width>80</width>
    <height>64</height>
    <align>right</align>
    <aligny>center</aligny>
    <font>JE_Light</font>
    <textcolor>{LIGHT}</textcolor>
    <label>$INFO[Weather.Temperature]</label>
    <visible>String.IsEqual(ListItem.Property(kind),weather)</visible>
</control>
'''
    return f'''<!-- The side panel (Left from the menu): Settings, Weather, Help -->
<control type="group">
    <visible>{PANEL_VIEW}</visible>
    <animation effect="slide" start="-{PANEL_W},0" end="0,0" time="200" tween="cubic" easing="out">Visible</animation>
    <animation effect="slide" start="0,0" end="-{PANEL_W},0" time="150">Hidden</animation>
    <control type="image">
        <left>0</left>
        <top>0</top>
        <width>{PANEL_W}</width>
        <height>1080</height>
        <texture colordiffuse="F007080C">jellyelec-white.png</texture>
    </control>
{indent(label(56, 64, 300, 40, "Jelly[COLOR FFAA5CC3]ELEC[/COLOR]", "JE_LabelBold", MUTED, shadow=False), 4)}{indent(label(56, 960, PANEL_W - 96, 80, "[B]RIGHT[/B] or [B]BACK[/B] to close", "JE_Light", MUTED, shadow=False), 4)}</control>
<control type="list" id="320">
    <left>0</left>
    <top>128</top>
    <width>{PANEL_W}</width>
    <height>240</height>
    <orientation>vertical</orientation>
    <onright>300</onright>
    <visible allowhiddenfocus="true">{PANEL_VIEW}</visible>
    <animation effect="slide" start="-{PANEL_W},0" end="0,0" time="200" tween="cubic" easing="out">Visible</animation>
    <itemlayout width="{PANEL_W}" height="76">
{indent(item(False), 8)}    </itemlayout>
    <focusedlayout width="{PANEL_W}" height="76">
{indent(item(True), 8)}    </focusedlayout>
</control>
'''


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
    menu_view += label(80, 1004, 460, 36, "[B]LEFT[/B]  Settings, weather and help", "JE_Light", MUTED)
    # The title in the corner (Play plays it): its poster, as tall as its name and details.
    corner = ('''<control type="image">
    <left>1764</left>
    <top>900</top>
    <width>60</width>
    <height>90</height>
    <aspectratio>scale</aspectratio>
    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(spot_poster)]</texture>
</control>
'''
              + label(916, 898, 824, 52, "$INFO[Window.Property(spot_name)]", "JE_LightLarge", WHITE, align="right")
              + label(916, 952, 824, 36, "$INFO[Window.Property(spot_meta)]", "JE_Light", SOFT, align="right"))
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

    rows_view = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="A807080C">jellyelec-white.png</texture>
</control>
'''
    rows_view += label(80, 40, 1200, 64, "$INFO[Window.Property(library_title)]", "JE_Menu", WHITE)
    details = (label(80, 860, 1700, 48, "$INFO[Window.Property(spot_name)]$INFO[Window.Property(spot_episode),  ·  ,]",
                     "JE_LightLarge", WHITE)
               + label(80, 910, 1700, 34, "$INFO[Window.Property(spot_meta)]", "JE_LabelBold", MUTED)
               + '''<control type="textbox">
    <left>80</left>
    <top>952</top>
    <width>1500</width>
    <height>82</height>
    <font>JE_Light</font>
    <textcolor>FFD5D6DE</textcolor>
    <label>$INFO[Window.Property(spot_plot)]</label>
</control>
''')
    rows_view += f'''<control type="group">
    <visible>!Control.HasFocus(131) + !Control.HasFocus(132) + !Control.HasFocus(140)</visible>
{indent(details, 4)}</control>
'''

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
    <animation effect="fade" start="100" end="35" time="150" condition="{PANEL_VIEW}">Conditional</animation>
{indent(menu_view, 4)}</control>
<control type="group">
    <visible>{ROWS_VIEW}</visible>
    <animation effect="fade" time="200">Visible</animation>
    <animation effect="fade" time="150">Hidden</animation>
{indent(rows_view, 4)}</control>
''' + suggestion_button() + side_panel())
    # The rows stay in the window (a hidden list can't take focus, and Right needs to reach
    # them from the menu), faded out until the rows view shows.
    rows = classic_rows().replace('<scrolltime tween="cubic" easing="out">220</scrolltime>',
                                  '<scrolltime tween="cubic" easing="out">220</scrolltime>\n' + indent(spotlight_row(), 12), 1)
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


def media_line(prefix, left, top, width):
    """The resolution and audio, as a line of text or as badges (Settings > Media details):
    media_details.py fills one and leaves the other empty."""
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
        <label>$INFO[Window.Property({prefix}_badge_{n})]</label>
        <visible>!String.IsEmpty(Window.Property({prefix}_badge_{n}))</visible>
    </control>
''' for n in range(1, 5))
    return (label(left, top, width, 40, f"$INFO[Window.Property({prefix}_media)]", "JE_LabelBold", SOFT, shadow=False)
            + f'''<control type="grouplist">
    <left>{left}</left>
    <top>{top + 2}</top>
    <width>{width}</width>
    <height>36</height>
    <orientation>horizontal</orientation>
    <itemgap>10</itemgap>
{badges}</control>
''')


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
    panel += media_line("focused", 40, 988, PANEL_W - 80)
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


# The detail page -------------------------------------------------------------------------

INFO_VIEW = "!String.IsEqual(Window.Property(view),rows)"
DETAIL_ROWS_VIEW = "String.IsEqual(Window.Property(view),rows)"
STRIP_W = 104
ICON_TOP, ICON_SIZE, ICON_GAP = 70, 64, 18
TEXT_LEFT, TEXT_RIGHT = 820, 1824
ROWS_LEFT = 180

# The icons, top to bottom: (control ID, texture, texture once selected, colour once selected
# and not focused, the property that hides it when empty). Watched and Favourite are toggles.
DETAIL_ICONS = (
    (301, "jellyelec-osd-play.png", None, None, "play_label"),
    (330, "jellyelec-ht-cinema.png", None, None, "cinema_label"),
    (303, "jellyelec-ht-trailer.png", None, None, "trailer_label"),
    (309, "jellyelec-ht-tracks.png", None, None, "tracks_label"),
    (305, "jellyelec-icon-check.png", "jellyelec-icon-check-on.png", "FF00A4DC", None),
    (306, "jellyelec-icon-heart.png", "jellyelec-icon-heart-on.png", "FFE0457B", None),
    (342, "jellyelec-icon-later.png", "jellyelec-icon-later-on.png", "FFC88BDC", "later_shown"),
    (340, "jellyelec-ht-more.png", None, None, None),
)
# The chips under MORE OF, in the order they show: genres, the studio, the directors.
DETAIL_CHIPS = ((312, "detail_genre_1"), (313, "detail_genre_2"), (314, "detail_genre_3"),
                (315, "detail_genre_4"), (311, "detail_studio"), (321, "detail_director_1"),
                (322, "detail_director_2"))


def icon_button(control_id, texture, selected_texture, selected_colour, hide_when_empty):
    """A round icon button: a radio button whose radio texture is the icon, so Watched and
    Favourite can show their state. The rest look the same either way. Focused, it sits in a
    dark circle with its icon in blue, as on the Jellyfin web style OSD."""
    on_texture = selected_texture or texture
    on_colour = selected_colour or "D9D5D6DE"
    visible = f"\n    <visible>!String.IsEmpty(Window.Property({hide_when_empty}))</visible>" if hide_when_empty else ""
    return f'''<control type="radiobutton" id="{control_id}">
    <width>{ICON_SIZE}</width>
    <height>{ICON_SIZE}</height>
    <label></label>
    <texturefocus>jellyelec-osd-web-focus.png</texturefocus>
    <texturenofocus>-</texturenofocus>
    <radioposx>16</radioposx>
    <radioposy>16</radioposy>
    <radiowidth>32</radiowidth>
    <radioheight>32</radioheight>
    <textureradioonfocus colordiffuse="{BLUE}">{on_texture}</textureradioonfocus>
    <textureradioonnofocus colordiffuse="{on_colour}">{on_texture}</textureradioonnofocus>
    <textureradioofffocus colordiffuse="{BLUE}">{texture}</textureradioofffocus>
    <textureradiooffnofocus colordiffuse="D9D5D6DE">{texture}</textureradiooffnofocus>{visible}
</control>
'''


def heading_and_value(heading, prop, value_height=36):
    """DIRECTOR over Brad Bird; hidden when there's nothing to say."""
    return f'''<control type="group">
    <width>470</width>
    <height>{30 + value_height + 20}</height>
    <visible>!String.IsEmpty(Window.Property({prop}))</visible>
{indent(label(0, 0, 470, 30, heading, "JE_Kicker", MUTED, shadow=False), 4)}{indent(label(0, 30, 470, value_height, f"$INFO[Window.Property({prop})]", "JE_Light", TEXT, shadow=False), 4)}</control>
'''


def chip(control_id, prop):
    return f'''<control type="button" id="{control_id}">
    <width min="60" max="520">auto</width>
    <height>40</height>
    <textoffsetx>20</textoffsetx>
    <align>center</align>
    <aligny>center</aligny>
    <font>JE_Light</font>
    <textcolor>{SOFT}</textcolor>
    <focusedcolor>{BLUE}</focusedcolor>
    <texturenofocus border="20" colordiffuse="17FFFFFF">jellyelec-pill.png</texturenofocus>
    <texturefocus border="20">jellyelec-focus-pill.png</texturefocus>
    <label>$INFO[Window.Property({prop})]</label>
    <visible>!String.IsEmpty(Window.Property({prop}))</visible>
</control>
'''


def detail_rows():
    """Classic's stack of rows (grouplist 450), under MORE OF: more of them in view, Left going
    round a row (Back returns to the icons), Up from the first to the chips, headings in HT Black's capitals."""
    block = classic_control("jellyelec-detail.xml", '<control type="grouplist" id="450">')
    block = re.sub(r"<top>730</top>(\s*)<width>1920</width>(\s*)<height>350</height>",
                   r"<top>170</top>\1<width>1920</width>\2<height>910</height>", block, count=1)
    assert "<top>170</top>" in block
    block = block.replace("<onup>300</onup>", "<onup>310</onup>")
    block = wrap_left(block, r"4\d0")
    block = block.replace("<left>96</left>", f"<left>{ROWS_LEFT}</left>")
    block = block.replace("<left>84</left>", f"<left>{ROWS_LEFT - 12}</left>")
    block = block.replace("<width>1836</width>", f"<width>{1920 - ROWS_LEFT + 12}</width>")
    block = block.replace("<colordiffuse>FFAA5CC3</colordiffuse>\n                            <visible>Control.HasFocus",
                          f"<colordiffuse>{BLUE}</colordiffuse>\n                            <visible>Control.HasFocus")
    return ht_headings(block).replace('<control type="grouplist" id="450">',
                                      '<control type="grouplist" id="450">\n            <onleft>300</onleft>\n'
                                      f'            <animation effect="fade" start="100" end="0" time="150" '
                                      f'condition="{INFO_VIEW}">Conditional</animation>', 1)


def detail():
    background = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <fadetime>400</fadetime>
    <texture background="true">$INFO[Window.Property(backdrop)]</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="CC07080C">jellyelec-white.png</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{STRIP_W}</width>
    <height>1080</height>
    <texture colordiffuse="9907080C">jellyelec-white.png</texture>
</control>
'''
    icons = "".join(icon_button(*icon) for icon in DETAIL_ICONS)
    strip = f'''<!-- The icons: ht_detail.py moves focus to the rows on Right -->
<control type="grouplist" id="300">
    <left>{(STRIP_W - ICON_SIZE) // 2}</left>
    <top>{ICON_TOP}</top>
    <width>{ICON_SIZE}</width>
    <height>{len(DETAIL_ICONS) * (ICON_SIZE + ICON_GAP)}</height>
    <orientation>vertical</orientation>
    <itemgap>{ICON_GAP}</itemgap>
    <animation effect="fade" start="100" end="0" time="150" condition="{DETAIL_ROWS_VIEW}">Conditional</animation>
{indent(icons, 4)}</control>
'''

    # The details, beside the poster.
    info = f'''<control type="image">
    <left>180</left>
    <top>72</top>
    <width>560</width>
    <height>840</height>
    <aspectratio>scale</aspectratio>
    <fadetime>300</fadetime>
    <texture background="true" diffuse="jellyelec-mask-poster-large.png">$INFO[Window.Property(poster)]</texture>
</control>
'''
    width = TEXT_RIGHT - TEXT_LEFT
    info += label(TEXT_LEFT, 64, width - 180, 72, "$INFO[Window.Property(title)]", "JE_Menu", WHITE)
    info += label(TEXT_RIGHT - 170, 64, 170, 72, "$INFO[Window.Property(year)]", "JE_Menu", WHITE, align="right")
    info += label(TEXT_LEFT, 142, width - 300, 34, "$INFO[Window.Property(kicker)]", "JE_Label", LILAC)
    info += label(TEXT_RIGHT - 300, 142, 300, 34, "$INFO[Window.Property(rating)]", "JE_Light", LIGHT, align="right")
    info += label(TEXT_LEFT, 180, width, 34, "$INFO[Window.Property(ht_meta)]", "JE_Light", LIGHT)
    left_column = (heading_and_value("DIRECTOR", "directors") + heading_and_value("WRITER", "writers")
                   + heading_and_value("AUDIO", "audio") + heading_and_value("SUBTITLES", "subtitles"))
    info += f'''<control type="grouplist">
    <left>{TEXT_LEFT}</left>
    <top>250</top>
    <width>470</width>
    <height>360</height>
    <orientation>vertical</orientation>
    <itemgap>0</itemgap>
{indent(left_column, 4)}</control>
<control type="group">
    <left>{TEXT_LEFT + 530}</left>
    <top>250</top>
    <visible>!String.IsEmpty(Window.Property(cast))</visible>
{indent(label(0, 0, 470, 30, "CAST", "JE_Kicker", MUTED, shadow=False), 4)}    <control type="textbox">
        <left>0</left>
        <top>32</top>
        <width>{width - 530}</width>
        <height>300</height>
        <font>JE_Light</font>
        <textcolor>{TEXT}</textcolor>
        <label>$INFO[Window.Property(cast)]</label>
    </control>
</control>
<control type="textbox">
    <left>{TEXT_LEFT}</left>
    <top>624</top>
    <width>{width}</width>
    <height>300</height>
    <font>JE_Light</font>
    <textcolor>{SOFT}</textcolor>
    <autoscroll delay="6000" time="2500" repeat="4000">true</autoscroll>
    <label>$INFO[Window.Property(plot)]</label>
</control>
'''
    info += media_line("detail", 180, 990, 1000)
    info += label(TEXT_RIGHT - 760, 990, 760, 40, "[B]RIGHT[/B]  Cast, more like this and extras", "JE_Light",
                  MUTED, align="right", shadow=False)
    tooltip = f'''<!-- The focused icon's name: ht_detail.py moves it beside the icon -->
<control type="button" id="350">
    <left>{STRIP_W}</left>
    <top>{ICON_TOP + 10}</top>
    <width min="40" max="700">auto</width>
    <height>44</height>
    <textoffsetx>18</textoffsetx>
    <aligny>center</aligny>
    <font>JE_Label</font>
    <textcolor>{WHITE}</textcolor>
    <disabledcolor>{WHITE}</disabledcolor>
    <texturenofocus border="22" colordiffuse="F007080C">jellyelec-pill.png</texturenofocus>
    <texturefocus border="22" colordiffuse="F007080C">jellyelec-pill.png</texturefocus>
    <enable>false</enable>
    <label>$INFO[Window.Property(tip)]</label>
    <visible>!String.IsEmpty(Window.Property(tip)) + ControlGroup(300).HasFocus() + {INFO_VIEW}</visible>
</control>
'''

    # The rows view's top: the title, and MORE OF with its chips.
    rows_top = (label(ROWS_LEFT, 36, 1100, 56, "$INFO[Window.Property(title)]", "JE_LightLarge", WHITE)
                + label(TEXT_RIGHT - 700, 36, 700, 56,
                        "$INFO[Window.Property(rows_meta),,     ][B]BACK[/B]  Back to the icons", "JE_Light", MUTED,
                        align="right"))
    rows_top += label(ROWS_LEFT, 108, 130, 40, "MORE OF", "JE_Kicker", MUTED, shadow=False,
                      visible="!String.IsEmpty(Window.Property(detail_studio)) | "
                              "!String.IsEmpty(Window.Property(detail_genre_1)) | "
                              "!String.IsEmpty(Window.Property(detail_director_1))")
    chips = "".join(chip(*entry) for entry in DETAIL_CHIPS)

    body = (background + strip
            + f'''<control type="group">
    <visible>{INFO_VIEW}</visible>
    <animation effect="fade" time="200">Visible</animation>
    <animation effect="fade" time="150">Hidden</animation>
{indent(info, 4)}</control>
''' + tooltip + f'''<control type="group">
    <visible>{DETAIL_ROWS_VIEW}</visible>
    <animation effect="fade" time="200">Visible</animation>
    <animation effect="fade" time="150">Hidden</animation>
{indent(rows_top, 4)}</control>
<!-- MORE OF: the genres, studio and directors, each opening the titles that share it. Faded
     rather than hidden in the details view, so focus can still reach it. -->
<control type="grouplist" id="310">
    <left>{ROWS_LEFT + 130}</left>
    <top>108</top>
    <width>{TEXT_RIGHT - ROWS_LEFT - 130}</width>
    <height>40</height>
    <orientation>horizontal</orientation>
    <itemgap>12</itemgap>
    <onleft>300</onleft>
    <onup>300</onup>
    <ondown>450</ondown>
    <animation effect="fade" start="100" end="0" time="150" condition="{INFO_VIEW}">Conditional</animation>
{indent(chips, 4)}</control>
''')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's detail page, HT Black look. Generated by tools/htblack_xml.py; run by
    resources/lib/ht_detail.py, which builds on detail.py.
      300  the icons: 301 Play, 330 Cinema mode, 303 Trailer, 309 Audio and subtitles,
           305 Watched, 306 Favourite and 342 Watch later (toggles), 340 More; 350 the
           tooltip beside them
      310  MORE OF: 312-315 genres, 311 studio, 321-322 directors
      450  the rows (Classic's, from jellyelec-detail.xml): 410 Seasons, 420 Cast and crew,
           430 More like this, 400 Special features
    view (info or rows) says which shows.
-->
<window>
    <defaultcontrol always="true">300</defaultcontrol>
    <backgroundcolor>0xFF07080C</backgroundcolor>
    <controls>
{indent(body, 8)}        {detail_rows()}
    </controls>
</window>
'''


# Pop-up lists: Classic's, with HT Black's focus ------------------------------------------

def dark_focus(page):
    """A Classic list's focused rows in HT Black's focus, as on the Jellyfin web style OSD: a
    dark fill inside a thin blue ring (jellyelec-focus-pill.png or -box.png) in place of the
    solid blue, with the row's name in blue. Only the focused layouts change."""
    def restyle(match):
        block = match.group(0)
        block = re.sub(r'<texture border="(\d+)">jellyelec-pill\.png</texture>(\s*)<colordiffuse>FF00A4DC</colordiffuse>',
                       r'<texture border="\1">jellyelec-focus-pill.png</texture>', block)
        block = block.replace('<texture border="16" colordiffuse="FF00A4DC">jellyelec-box.png</texture>',
                              '<texture border="16">jellyelec-focus-box.png</texture>')
        # The name (the first bold label) in blue; the rest light.
        block = block.replace("<font>JE_LabelBold</font>\n                    <textcolor>FFFFFFFF</textcolor>",
                              f"<font>JE_LabelBold</font>\n                    <textcolor>{BLUE}</textcolor>", 1)
        block = block.replace("<font>JE_LabelBold</font>\n                        <textcolor>FFFFFFFF</textcolor>",
                              f"<font>JE_LabelBold</font>\n                        <textcolor>{BLUE}</textcolor>", 1)
        block = block.replace("<textcolor>FFE6F6FC</textcolor>", f"<textcolor>{SOFT}</textcolor>")
        block = block.replace("<colordiffuse>FFFFFFFF</colordiffuse>", f"<colordiffuse>{BLUE}</colordiffuse>")
        return block
    restyled = re.sub(r"<focusedlayout\b.*?</focusedlayout>", restyle, page, flags=re.S)
    assert "jellyelec-focus-" in restyled, "no focused row found to restyle"
    return restyled


def ht_copy(file_name):
    """htblack-<name>.xml: Classic's jellyelec-<name>.xml with HT Black's focus."""
    page = (SKIN / file_name).read_text(encoding="utf-8")
    page = page.replace("<!--", "<!--\n    HT Black's copy of " + file_name + ", made by tools/htblack_xml.py with the\n"
                        "    focused rows restyled (dark_focus()); change the Classic file, then run that.\n", 1)
    return dark_focus(page)


# Help ------------------------------------------------------------------------------------

def help_page():
    """Help (help_screen.py): the screens down the left, the focused one's keys on the right."""
    screen_item = lambda focused: f'''<control type="image">
    <left>-40</left>
    <top>6</top>
    <width>{PANEL_W - 32 + 40}</width>
    <height>60</height>
    <texture border="30">jellyelec-focus-pill.png</texture>
    <visible>{"Control.HasFocus(100)" if focused else "false"}</visible>
</control>
<control type="label">
    <left>56</left>
    <top>6</top>
    <width>{PANEL_W - 100}</width>
    <height>60</height>
    <aligny>center</aligny>
    <font>JE_MenuSmall</font>
    <textcolor>{BLUE if focused else SOFT}</textcolor>
    <label>$INFO[ListItem.Label]</label>
</control>
'''
    key_item = f'''<control type="label">
    <left>0</left>
    <top>0</top>
    <width>250</width>
    <height>56</height>
    <aligny>center</aligny>
    <font>JE_LabelBold</font>
    <textcolor>{LILAC}</textcolor>
    <label>$INFO[ListItem.Label]</label>
</control>
<control type="label">
    <left>280</left>
    <top>0</top>
    <width>1000</width>
    <height>56</height>
    <aligny>center</aligny>
    <font>JE_Light</font>
    <textcolor>{SOFT}</textcolor>
    <label>$INFO[ListItem.Label2]</label>
</control>
'''
    body = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="FF07080C">jellyelec-white.png</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{PANEL_W}</width>
    <height>1080</height>
    <texture colordiffuse="08FFFFFF">jellyelec-white.png</texture>
</control>
''' + label(56, 64, 300, 40, "HELP", "JE_LabelBold", MUTED, shadow=False) + f'''<control type="list" id="100">
    <left>0</left>
    <top>128</top>
    <width>{PANEL_W}</width>
    <height>880</height>
    <orientation>vertical</orientation>
    <itemlayout width="{PANEL_W}" height="72">
{indent(screen_item(False), 8)}    </itemlayout>
    <focusedlayout width="{PANEL_W}" height="72">
{indent(screen_item(True), 8)}    </focusedlayout>
</control>
''' + label(PANEL_W + 80, 56, 1300, 72, "$INFO[Window.Property(page)]", "JE_Menu", WHITE, shadow=False) \
      + label(PANEL_W + 80, 132, 1300, 36, "$INFO[Window.Property(summary)]", "JE_Light", MUTED, shadow=False) \
      + f'''<control type="list" id="200">
    <left>{PANEL_W + 80}</left>
    <top>220</top>
    <width>1300</width>
    <height>800</height>
    <orientation>vertical</orientation>
    <itemlayout width="1300" height="76">
{indent(key_item, 8)}    </itemlayout>
    <focusedlayout width="1300" height="76">
{indent(key_item, 8)}    </focusedlayout>
</control>
'''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's Help, HT Black look (the side panel on the home screen opens it). Generated by
    tools/htblack_xml.py; filled by resources/lib/help_screen.py.
      100  the screens
      200  the focused screen's keys (label: the key; label2: what it does)
-->
<window>
    <defaultcontrol always="true">100</defaultcontrol>
    <animation effect="fade" time="200">WindowOpen</animation>
    <animation effect="fade" time="150">WindowClose</animation>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''


# A show's seasons and episodes --------------------------------------------------------------

SHOW_PANE_W = 560
EPISODES_LEFT, EPISODES_RIGHT = 620, 1824
EPISODE_H = 204
THUMB_W, THUMB_H = 320, 180


def season_entry(focused):
    """A season in the left pane, as the home menu's entries: in focus, HT Black's focus; the
    season showing while the episodes have focus, a lilac bar beside it."""
    focus_bar = f'''<control type="image">
    <left>-40</left>
    <top>4</top>
    <width>{SHOW_PANE_W}</width>
    <height>62</height>
    <texture border="31">jellyelec-focus-pill.png</texture>
    <visible>Control.HasFocus({SEASON_BAR_ID})</visible>
</control>
<control type="image">
    <left>0</left>
    <top>10</top>
    <width>6</width>
    <height>50</height>
    <texture colordiffuse="FFAA5CC3">jellyelec-white.png</texture>
    <visible>!Control.HasFocus({SEASON_BAR_ID})</visible>
</control>
''' if focused else ""
    name_colour = BLUE if focused else SOFT
    return focus_bar + f'''<control type="label">
    <left>80</left>
    <top>4</top>
    <width>{SHOW_PANE_W - 200}</width>
    <height>62</height>
    <aligny>center</aligny>
    <font>JE_MenuSmall</font>
    <textcolor>{name_colour}</textcolor>
    <label>$INFO[ListItem.Label]</label>
    {"<visible>Control.HasFocus(" + str(SEASON_BAR_ID) + ")</visible>" if focused else ""}
</control>
''' + (f'''<control type="label">
    <left>80</left>
    <top>4</top>
    <width>{SHOW_PANE_W - 200}</width>
    <height>62</height>
    <aligny>center</aligny>
    <font>JE_MenuSmall</font>
    <textcolor>{WHITE}</textcolor>
    <label>$INFO[ListItem.Label]</label>
    <visible>!Control.HasFocus({SEASON_BAR_ID})</visible>
</control>
''' if focused else "")


def episode_row(focused):
    """An episode: its picture (with a progress bar, or a dot once watched), its number and
    name, length and how far you've got; in focus, in HT Black's focus with its plot."""
    frame = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{EPISODES_RIGHT - EPISODES_LEFT}</width>
    <height>{EPISODE_H - 8}</height>
    <texture border="16">jellyelec-focus-box.png</texture>
    <visible>Control.HasFocus({EPISODE_LIST_ID})</visible>
</control>
''' if focused else ""
    title = BLUE if focused else WHITE
    text_left = 12 + THUMB_W + 28
    text_w = EPISODES_RIGHT - EPISODES_LEFT - text_left - 24
    body = frame + f'''<control type="image">
    <left>12</left>
    <top>8</top>
    <width>{THUMB_W}</width>
    <height>{THUMB_H}</height>
    <aspectratio>scale</aspectratio>
    <texture background="true" diffuse="jellyelec-mask-landscape.png">$INFO[ListItem.Art(thumb)]</texture>
</control>
<control type="progress">
    <left>24</left>
    <top>{8 + THUMB_H - 16}</top>
    <width>{THUMB_W - 24}</width>
    <height>6</height>
    <texturebg colordiffuse="4DFFFFFF">jellyelec-white.png</texturebg>
    <midtexture colordiffuse="FFAA5CC3">jellyelec-white.png</midtexture>
    <info>ListItem.PercentPlayed</info>
    <visible>Integer.IsGreater(ListItem.PercentPlayed,0) + String.IsEmpty(ListItem.Property(watched))</visible>
</control>
<control type="image">
    <left>{12 + THUMB_W - 42}</left>
    <top>18</top>
    <width>30</width>
    <height>30</height>
    <texture colordiffuse="FFAA5CC3">jellyelec-icon-check-on.png</texture>
    <visible>!String.IsEmpty(ListItem.Property(watched))</visible>
</control>
''' + label(text_left, 14, text_w, 44, "$INFO[ListItem.Label]", "JE_LightLarge", title, shadow=False)
    if focused:
        body += f'''<control type="group">
    <visible>Control.HasFocus({EPISODE_LIST_ID})</visible>
{indent(label(text_left, 60, text_w, 32, "$INFO[Window.Property(episode_meta)]", "JE_Light", MUTED, shadow=False), 4)}    <control type="textbox">
        <left>{text_left}</left>
        <top>96</top>
        <width>{text_w}</width>
        <height>96</height>
        <font>JE_Light</font>
        <textcolor>{SOFT}</textcolor>
        <autoscroll delay="6000" time="2500" repeat="4000">true</autoscroll>
        <label>$INFO[Window.Property(episode_plot)]</label>
    </control>
</control>
<control type="group">
    <visible>!Control.HasFocus({EPISODE_LIST_ID})</visible>
{indent(label(text_left, 60, text_w, 32, "$INFO[ListItem.Property(runtime)]$INFO[ListItem.Property(status),  ·  ,]", "JE_Light", MUTED, shadow=False), 4)}</control>
'''
    else:
        body += label(text_left, 60, text_w, 32, "$INFO[ListItem.Property(runtime)]$INFO[ListItem.Property(status),  ·  ,]",
                      "JE_Light", MUTED, shadow=False)
    return body


SEASON_BAR_ID, EPISODE_LIST_ID = 600, 610


def episodes_page():
    body = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <aspectratio>scale</aspectratio>
    <fadetime>400</fadetime>
    <texture background="true">$INFO[Window.Property(backdrop)]</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="C707080C">jellyelec-white.png</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{SHOW_PANE_W}</width>
    <height>1080</height>
    <texture colordiffuse="8C07080C">jellyelec-white.png</texture>
</control>
'''
    body += label(80, 50, SHOW_PANE_W - 120, 64, "$INFO[Window.Property(series_caps)]", "JE_Menu", WHITE)
    body += label(80, 122, SHOW_PANE_W - 120, 36, "$INFO[Window.Property(series_meta)]", "JE_Light", LIGHT)
    body += f'''<control type="textbox">
    <left>80</left>
    <top>172</top>
    <width>{SHOW_PANE_W - 140}</width>
    <height>200</height>
    <font>JE_Light</font>
    <textcolor>{SOFT}</textcolor>
    <autoscroll delay="6000" time="2500" repeat="4000">true</autoscroll>
    <label>$INFO[Window.Property(series_plot)]</label>
</control>
<control type="list" id="{SEASON_BAR_ID}">
    <left>0</left>
    <top>400</top>
    <width>{SHOW_PANE_W}</width>
    <height>640</height>
    <orientation>vertical</orientation>
    <onright>{EPISODE_LIST_ID}</onright>
    <scrolltime tween="cubic" easing="out">200</scrolltime>
    <itemlayout width="{SHOW_PANE_W}" height="72">
{indent(season_entry(False), 8)}    </itemlayout>
    <focusedlayout width="{SHOW_PANE_W}" height="72">
{indent(season_entry(True), 8)}    </focusedlayout>
</control>
'''
    body += label(EPISODES_LEFT, 50, 800, 40, "$INFO[Window.Property(season_heading)]", "JE_LabelBold", LILAC, shadow=False)
    body += label(EPISODES_RIGHT - 600, 50, 600, 40, "$INFO[Window.Property(season_progress)]", "JE_Light", MUTED,
                  align="right", shadow=False)
    body += f'''<control type="list" id="{EPISODE_LIST_ID}">
    <left>{EPISODES_LEFT}</left>
    <top>104</top>
    <width>{EPISODES_RIGHT - EPISODES_LEFT}</width>
    <height>{1080 - 104 - 24}</height>
    <orientation>vertical</orientation>
    <onleft>{SEASON_BAR_ID}</onleft>
    <scrolltime tween="cubic" easing="out">220</scrolltime>
    <itemlayout width="{EPISODES_RIGHT - EPISODES_LEFT}" height="{EPISODE_H}">
{indent(episode_row(False), 8)}    </itemlayout>
    <focusedlayout width="{EPISODES_RIGHT - EPISODES_LEFT}" height="{EPISODE_H}">
{indent(episode_row(True), 8)}    </focusedlayout>
</control>
'''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    A show's seasons and episodes, HT Black look (mockups 8a and 8b). Generated by
    tools/htblack_xml.py; run by resources/lib/ht_episodes.py, which builds on episodes.py.
      600  the seasons, down the left
      610  the chosen season's episodes
-->
<window>
    <defaultcontrol always="true">{EPISODE_LIST_ID}</defaultcontrol>
    <backgroundcolor>0xFF07080C</backgroundcolor>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''


# Search: Classic's, in HT Black's style ------------------------------------------------------

def ht_search(page):
    """htblack-search.xml from Classic's jellyelec-search.xml (tools/search_xml.py), restyled:
    HT Black's dark focus for the keys, buttons and recent searches, a dark field for what's
    typed, blue rings on the results, and lilac capitals for the headings (mockups 9a, 9b)."""
    def sub(pattern, replacement, text, count=0):
        changed, made = re.subn(pattern, replacement, text, count=count, flags=re.S)
        assert made, f"nothing matched {pattern!r}"
        return changed

    page = page.replace("<!--", "<!--\n    HT Black's copy of jellyelec-search.xml, made by tools/htblack_xml.py (ht_search());\n"
                        "    change tools/search_xml.py, then run both.\n", 1)
    page = sub(r"<backgroundcolor>0xFF0B0C11</backgroundcolor>", "<backgroundcolor>0xFF07080C</backgroundcolor>", page)
    # The title, as HT Black's small capitals.
    page = sub(r"<font>JE_TitleSmall</font>(\s*)<textcolor>FFF2F2F5</textcolor>(\s*)<label>Search</label>",
               rf"<font>JE_LabelBold</font>\1<textcolor>{MUTED}</textcolor>\2<label>SEARCH</label>", page, 1)
    # What's typed: in a dark field with a thin blue ring.
    page = sub(r'<texture border="32">jellyelec-pill\.png</texture>(\s*)<colordiffuse>1AFFFFFF</colordiffuse>',
               r'<texture border="32">jellyelec-focus-pill.png</texture>', page, 1)
    # The keys' and recent searches' focus.
    def dark(match):
        block = match.group(0)
        if "Control.HasFocus(800)" not in block and "Control.HasFocus(820)" not in block:
            return block
        block = re.sub(r'<texture border="(\d+)">jellyelec-pill\.png</texture>(\s*)<colordiffuse>FF00A4DC</colordiffuse>',
                       r'<texture border="\1">jellyelec-focus-pill.png</texture>', block)
        return block.replace("<textcolor>FFFFFFFF</textcolor>", f"<textcolor>{BLUE}</textcolor>")
    page = re.sub(r"<focusedlayout\b.*?</focusedlayout>", dark, page, flags=re.S)
    # Space, Delete and Clear.
    page = sub(r'<focusedcolor>FFFFFFFF</focusedcolor>(\s*)<texturefocus border="28" colordiffuse="FF00A4DC">jellyelec-pill\.png</texturefocus>',
               rf'<focusedcolor>{BLUE}</focusedcolor>\1<texturefocus border="28">jellyelec-focus-pill.png</texturefocus>', page)
    # The results' focus rings in blue, as the rest of HT Black's.
    page = sub(r"(jellyelec-ring(?:-round)?\.png</texture>\s*)<colordiffuse>FFAA5CC3</colordiffuse>",
               rf"\1<colordiffuse>{BLUE}</colordiffuse>", page)
    # Headings: lilac capitals, the count after them as it was.
    page = sub(r"<font>JE_Heading</font>(\s*)<textcolor>FFF2F2F5</textcolor>(\s*)<label>([A-Za-z ]+)(\$INFO\[[^<]*)?</label>",
               lambda m: (f"<font>JE_LabelBold</font>{m.group(1)}<textcolor>{LILAC}</textcolor>{m.group(2)}"
                          f"<label>{m.group(3).upper()}{m.group(4) or ''}</label>"), page)
    page = sub(r"<label>Recent</label>", "<label>RECENT</label>", page, 1)
    return page


# Need a suggestion?: Classic's Something to watch, in HT Black's style ---------------------

def ht_something(page):
    """htblack-something.xml from Classic's jellyelec-something.xml (tools/something_xml.py),
    under HT Black's name for it, Need a suggestion?, with HT Black's dark focus: a choice's
    ring is blue, or lilac once it's chosen (something_to_watch.py's ring_ properties). The
    key hints go, as Help explains them."""
    def sub(pattern, replacement, text, count=0):
        changed, made = re.subn(pattern, replacement, text, count=count, flags=re.S)
        assert made, f"nothing matched {pattern!r}"
        return changed

    page = page.replace("<!--", "<!--\n    HT Black's copy of jellyelec-something.xml, made by tools/htblack_xml.py\n"
                        "    (ht_something()); change tools/something_xml.py, then run both.\n", 1)
    page = sub(r"<backgroundcolor>0xFF0B0C11</backgroundcolor>", "<backgroundcolor>0xFF07080C</backgroundcolor>", page)
    page = sub(r"<label>Something to watch</label>", "<label>NEED A SUGGESTION?</label>", page)
    for name in ("Mood", "Length", "Era", "Seen it?"):
        page = sub(rf"<textcolor>FFD5D6DE</textcolor>(\s*)<label>{re.escape(name)}</label>",
                   rf"<textcolor>{MUTED}</textcolor>\1<label>{name.upper()}</label>", page, 1)
    # The choices: the ring tinted per choice.
    page = sub(r'<texturefocus border="26" colordiffuse="FF00A4DC">jellyelec-pill\.png</texturefocus>(\s*)'
               r'<texturenofocus border="26" colordiffuse="\$INFO\[Window\.Property\(tint_(\d+)\)\]">',
               r'<texturefocus border="26" colordiffuse="$INFO[Window.Property(ring_\2)]">jellyelec-focus-pill-ring.png</texturefocus>\1'
               r'<texturenofocus border="26" colordiffuse="$INFO[Window.Property(tint_\2)]">', page)
    # The other buttons (Find three films, Play, Details, Three more and the rest).
    page = sub(r'<texturefocus border="(\d+)" colordiffuse="FF00A4DC">jellyelec-pill\.png</texturefocus>',
               r'<texturefocus border="\1">jellyelec-focus-pill.png</texturefocus>', page)
    page = page.replace("<focusedcolor>FFFFFFFF</focusedcolor>", f"<focusedcolor>{BLUE}</focusedcolor>")
    # No key hints.
    page = sub(r'\s*<control type="label">(?:(?!</control>).)*<label>OK  [^<]*</label>(?:(?!</control>).)*</control>', "", page)
    return page


# Weather -----------------------------------------------------------------------------------

def weather_page():
    """The forecast (weather_screen.py, mockup 10): now down the left, the next hours and the
    week beside it."""
    facts = "".join(
        label(80, 420 + (n - 1) * 52, 220, 40, f"$INFO[Window.Property(fact_{n}_name)]", "JE_Light", MUTED, shadow=False)
        + label(300, 420 + (n - 1) * 52, 180, 40, f"$INFO[Window.Property(fact_{n}_value)]", "JE_Light", LIGHT,
                align="right", shadow=False)
        for n in range(1, 6))
    hour = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>140</width>
    <height>190</height>
    <texture border="16" colordiffuse="0DFFFFFF">jellyelec-box.png</texture>
</control>
{label(0, 18, 140, 30, "$INFO[ListItem.Label]", "JE_Light", MUTED, align="center", shadow=False)}<control type="image">
    <left>46</left>
    <top>62</top>
    <width>48</width>
    <height>48</height>
    <texture>$INFO[ListItem.Icon]</texture>
</control>
{label(0, 126, 140, 44, "$INFO[ListItem.Label2]", "JE_LightLarge", WHITE, align="center", shadow=False)}'''
    week_w = 1824 - 620
    day = lambda focused: (f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>{week_w}</width>
    <height>84</height>
    <texture border="16">jellyelec-focus-box.png</texture>
    <visible>Control.HasFocus(200)</visible>
</control>
''' if focused else "") + label(24, 0, 260, 84, "$INFO[ListItem.Label]", "JE_LightLarge", BLUE if focused else WHITE, shadow=False) + f'''<control type="image">
    <left>290</left>
    <top>20</top>
    <width>44</width>
    <height>44</height>
    <texture>$INFO[ListItem.Icon]</texture>
</control>
{label(360, 0, 400, 84, "$INFO[ListItem.Label2]", "JE_Light", LIGHT, shadow=False)}{label(770, 0, 90, 84, "$INFO[ListItem.Property(low)]", "JE_Light", MUTED, align="right", shadow=False)}<control type="image">
    <left>884</left>
    <top>38</top>
    <width>200</width>
    <height>8</height>
    <texture border="4" colordiffuse="1AFFFFFF">jellyelec-pill.png</texture>
</control>
<control type="ranges">
    <left>884</left>
    <top>38</top>
    <width>200</width>
    <height>8</height>
    <texturebg>-</texturebg>
    <lefttexture>-</lefttexture>
    <midtexture>jellyelec-range.png</midtexture>
    <righttexture>-</righttexture>
    <info>ListItem.Property(range)</info>
</control>
{label(1104, 0, 90, 84, "$INFO[ListItem.Property(high)]", "JE_Light", WHITE, shadow=False)}'''
    no_hours = "String.IsEmpty(Window.Property(has_hours))"
    body = f'''<control type="image">
    <left>0</left>
    <top>0</top>
    <width>1920</width>
    <height>1080</height>
    <texture colordiffuse="FF07080C">jellyelec-white.png</texture>
</control>
<control type="image">
    <left>0</left>
    <top>0</top>
    <width>560</width>
    <height>1080</height>
    <texture colordiffuse="08FFFFFF">jellyelec-white.png</texture>
</control>
''' + label(80, 50, 400, 40, "WEATHER", "JE_LabelBold", MUTED, shadow=False) \
      + label(80, 92, 440, 56, "$INFO[Window.Property(location)]", "JE_Menu", WHITE, shadow=False) \
      + f'''<control type="image">
    <left>80</left>
    <top>180</top>
    <width>110</width>
    <height>110</height>
    <texture>$INFO[Window.Property(icon)]</texture>
</control>
''' + label(210, 170, 320, 130, "$INFO[Window.Property(temperature)]", "JE_LightHuge", WHITE, shadow=False) \
      + label(80, 318, 440, 44, "$INFO[Window.Property(conditions)]", "JE_LightLarge", SOFT, shadow=False) \
      + facts \
      + f'''<control type="group">
    <visible>!{no_hours}</visible>
{indent(label(620, 50, 800, 40, "THE NEXT HOURS", "JE_LabelBold", LILAC, shadow=False), 4)}    <control type="list" id="100">
        <left>620</left>
        <top>96</top>
        <width>{week_w}</width>
        <height>190</height>
        <orientation>horizontal</orientation>
        <itemlayout width="152" height="190">
{indent(hour, 12)}        </itemlayout>
        <focusedlayout width="152" height="190">
{indent(hour, 12)}        </focusedlayout>
    </control>
</control>
<control type="group">
    <animation effect="slide" start="0,0" end="0,-290" time="0" condition="{no_hours}">Conditional</animation>
{indent(label(620, 340, 800, 40, "THE WEEK", "JE_LabelBold", LILAC, shadow=False), 4)}    <control type="list" id="200">
        <left>620</left>
        <top>384</top>
        <width>{week_w}</width>
        <height>{7 * 90}</height>
        <orientation>vertical</orientation>
        <itemlayout width="{week_w}" height="90">
{indent(day(False), 12)}        </itemlayout>
        <focusedlayout width="{week_w}" height="90">
{indent(day(True), 12)}        </focusedlayout>
    </control>
</control>
'''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    The weather forecast, HT Black look (mockup 10), from the home screen's side panel.
    Generated by tools/htblack_xml.py; filled by resources/lib/weather_screen.py.
      100  the next hours
      200  the week
-->
<window>
    <defaultcontrol always="true">200</defaultcontrol>
    <animation effect="fade" time="200">WindowOpen</animation>
    <animation effect="fade" time="150">WindowClose</animation>
    <controls>
{indent(body, 8)}    </controls>
</window>
'''


# The smaller screens: Classic's, with HT Black's focus ---------------------------------------

# Classic screens HT Black takes as they are but for the focus (and its background): cast
# pages, Settings and the screens it opens (file browser, network, Bluetooth, Quick Connect,
# TMDb), the pop-ups and the ones during playback.
RESTYLED = ("person", "filmography", "settings", "files", "network", "bluetooth", "quickconnect",
            "tmdbkey", "tmdbtitle", "question", "progress", "chapters", "upnext", "upnext-film",
            "skipintro", "keyboard", "mediainfo", "artwork", "cinema")


def ht_restyle(page, name):
    """htblack-<name>.xml from Classic's jellyelec-<name>.xml: buttons and focused rows take
    HT Black's dark focus (a dark fill in a thin blue ring, the text blue), focus rings on
    pictures turn blue, and the background matches HT Black's. None if there's nothing to
    change, so Classic's file is used as it is."""
    original = page
    page = page.replace("<backgroundcolor>0xFF0B0C11</backgroundcolor>", "<backgroundcolor>0xFF07080C</backgroundcolor>")
    # Buttons.
    page = re.sub(r'<texturefocus border="(\d+)" colordiffuse="FF00A4DC">jellyelec-pill\.png</texturefocus>',
                  r'<texturefocus border="\1">jellyelec-focus-pill.png</texturefocus>', page)
    page = page.replace("<focusedcolor>FFFFFFFF</focusedcolor>", f"<focusedcolor>{BLUE}</focusedcolor>")

    # Focused rows in lists: the blue pill or box, and the white text on it.
    def dark(match):
        block = match.group(0)
        restyled = re.sub(r'<texture border="(\d+)">jellyelec-pill\.png</texture>(\s*)<colordiffuse>FF00A4DC</colordiffuse>',
                          r'<texture border="\1">jellyelec-focus-pill.png</texture>', block)
        restyled = re.sub(r'<texture border="(\d+)">jellyelec-box\.png</texture>(\s*)<colordiffuse>FF00A4DC</colordiffuse>',
                          r'<texture border="\1">jellyelec-focus-box.png</texture>', restyled)
        if restyled != block:
            restyled = restyled.replace("<textcolor>FFFFFFFF</textcolor>", f"<textcolor>{BLUE}</textcolor>")
        return restyled
    page = re.sub(r"<focusedlayout\b.*?</focusedlayout>", dark, page, flags=re.S)
    # Rows whose focus is a purple ring (Settings' and the file browser's): HT Black's focus.
    page = re.sub(r'<texture border="(\d+)">jellyelec-pill-ring\.png</texture>(\s*)<colordiffuse>FFAA5CC3</colordiffuse>',
                  r'<texture border="\1">jellyelec-focus-pill.png</texture>', page)
    # Focus rings on posters and photos: blue, as the rest of HT Black's.
    page = re.sub(r"(jellyelec-ring(?:-round)?\.png</texture>\s*)<colordiffuse>FFAA5CC3</colordiffuse>",
                  rf"\1<colordiffuse>{BLUE}</colordiffuse>", page)
    if page == original:
        return None
    return page.replace("<!--", f"<!--\n    HT Black's copy of jellyelec-{name}.xml, made by tools/htblack_xml.py (ht_restyle());\n"
                        "    change the Classic file (or the tool that makes it), then run this one.\n", 1)


(SKIN / "htblack-home.xml").write_text(home(), encoding="utf-8")
(SKIN / "htblack-library.xml").write_text(library(), encoding="utf-8")
(SKIN / "htblack-detail.xml").write_text(detail(), encoding="utf-8")
(SKIN / "htblack-help.xml").write_text(help_page(), encoding="utf-8")
(SKIN / "htblack-weather.xml").write_text(weather_page(), encoding="utf-8")
(SKIN / "htblack-episodes.xml").write_text(episodes_page(), encoding="utf-8")
(SKIN / "htblack-something.xml").write_text(ht_something((SKIN / "jellyelec-something.xml").read_text(encoding="utf-8")),
                                            encoding="utf-8")
(SKIN / "htblack-search.xml").write_text(ht_search((SKIN / "jellyelec-search.xml").read_text(encoding="utf-8")),
                                         encoding="utf-8")
for name in RESTYLED:
    restyled = ht_restyle((SKIN / f"jellyelec-{name}.xml").read_text(encoding="utf-8"), name)
    if restyled:
        (SKIN / f"htblack-{name}.xml").write_text(restyled, encoding="utf-8")
    else:
        print(f"  jellyelec-{name}.xml: nothing to restyle, Classic's is used")
for name in ("picker", "filters"):
    (SKIN / f"htblack-{name}.xml").write_text(ht_copy(f"jellyelec-{name}.xml"), encoding="utf-8")
print("Wrote htblack-home.xml, -library.xml, -detail.xml, -episodes.xml, -search.xml, -something.xml, -help.xml, "
      "-weather.xml, -picker.xml, -filters.xml and the restyled smaller screens")
