"""Generates the cast info screens: the person card (jellyelec-person.xml), a full filmography
(jellyelec-filmography.xml), a title that isn't in your library (jellyelec-tmdbtitle.xml) and
the TMDB key screen (jellyelec-tmdbkey.xml).

Run from anywhere:  python3 tools/cast_xml.py
"""

import pathlib

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

BLUE = "FF00A4DC"
PURPLE = "FFAA5CC3"
LILAC = "FFC88BDC"  # the kicker over a name: JellyELEC's purple, lighter to read on dark
TEXT = "FFF2F2F5"
SOFT = "FFD5D6DE"
MUTED = "FF8D90A0"
BACKGROUND = "0xFF0B0C11"
TMDB_NAVY = "FF0D253F"
TMDB_GREEN = "FF90CEA1"

LEFT = 120


def window(comment, default, body):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
{comment}
-->
<window>
    <defaultcontrol always="true">{default}</defaultcontrol>
    <backgroundcolor>{BACKGROUND}</backgroundcolor>
    <controls>
{body}
    </controls>
</window>
'''


def backdrop(dim="40FFFFFF"):
    """The title's fanart, dimmed far down: the page sits on top of it."""
    return f'''        <control type="image">
            <left>0</left>
            <top>0</top>
            <width>1920</width>
            <height>1080</height>
            <aspectratio>scale</aspectratio>
            <colordiffuse>{dim}</colordiffuse>
            <fadetime>400</fadetime>
            <texture background="true">$INFO[Window.Property(backdrop)]</texture>
        </control>
'''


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


def pill(control_id, text, bold=False, visible="", ids=""):
    """A button sized to its label, Jellyfin blue when focused, as on the detail page."""
    visible_line = f"\n                <visible>{visible}</visible>" if visible else ""
    return f'''            <control type="button" id="{control_id}">
                <width min="150" max="760">auto</width>
                <height>64</height>
                <textoffsetx>34</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>{"JE_LabelBold" if bold else "JE_Label"}</font>
                <textcolor>{SOFT}</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="32" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="32" colordiffuse="24FFFFFF">jellyelec-pill.png</texturenofocus>
                <label>{text}</label>{ids}{visible_line}
            </control>
'''


def chip(text, visible, colour=SOFT, fill="1FFFFFFF", font="JE_Small"):
    """A pill that only shows something: it can't be focused."""
    return f'''            <control type="button">
                <width min="60" max="700">auto</width>
                <height>44</height>
                <textoffsetx>20</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>{font}</font>
                <enable>false</enable>
                <disabledcolor>{colour}</disabledcolor>
                <textcolor>{colour}</textcolor>
                <texturenofocus border="22" colordiffuse="{fill}">jellyelec-pill.png</texturenofocus>
                <texturefocus border="22" colordiffuse="{fill}">jellyelec-pill.png</texturefocus>
                <label>{text}</label>
                <visible>{visible}</visible>
            </control>
'''


def qr(left, top, size, caption, note, visible):
    """A QR code on white, with a caption under it."""
    return f'''        <control type="group">
            <left>{left}</left>
            <top>{top}</top>
            <visible>{visible}</visible>
            <control type="image">
                <left>0</left>
                <top>0</top>
                <width>{size}</width>
                <height>{size}</height>
                <texture border="18" colordiffuse="FFFFFFFF">jellyelec-pill.png</texture>
            </control>
            <control type="image">
                <left>0</left>
                <top>0</top>
                <width>{size}</width>
                <height>{size}</height>
                <aspectratio>keep</aspectratio>
                <texture>{caption[0]}</texture>
            </control>
            <control type="label">
                <left>-40</left>
                <top>{size + 14}</top>
                <width>{size + 80}</width>
                <height>32</height>
                <align>center</align>
                <font>JE_LabelBold</font>
                <textcolor>{TEXT}</textcolor>
                <label>{caption[1]}</label>
            </control>
            <!-- Room for two lines: a note that wraps keeps its second line -->
            <control type="textbox">
                <left>-30</left>
                <top>{size + 50}</top>
                <width>{size + 60}</width>
                <height>96</height>
                <align>center</align>
                <font>JE_Small</font>
                <textcolor>{MUTED}</textcolor>
                <label>{note}</label>
            </control>
        </control>
'''


def hints(text, top=1026):
    return label(1100, top, 700, 32, text, font="JE_Small", colour=MUTED, extra="            <align>right</align>\n")


def poster_list(control_id, top, onup, ondown=""):
    """A row of posters, as More like this on the detail page."""
    down = f"\n            <ondown>{ondown}</ondown>" if ondown else ""
    return f'''        <control type="list" id="{control_id}">
            <left>{LEFT - 12}</left>
            <top>{top}</top>
            <width>{1920 - LEFT + 12}</width>
            <height>306</height>
            <onup>{onup}</onup>{down}
            <orientation>horizontal</orientation>
            <scrolltime tween="cubic" easing="out">220</scrolltime>
            <itemlayout width="204" height="306">
                <control type="image">
                    <left>12</left>
                    <top>16</top>
                    <width>180</width>
                    <height>270</height>
                    <aspectratio>scale</aspectratio>
                    <colordiffuse>D9FFFFFF</colordiffuse>
                    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
                </control>
            </itemlayout>
            <focusedlayout width="204" height="306">
                <control type="image">
                    <left>4</left>
                    <top>8</top>
                    <width>196</width>
                    <height>286</height>
                    <texture border="18">jellyelec-ring.png</texture>
                    <colordiffuse>{PURPLE}</colordiffuse>
                    <visible>Control.HasFocus({control_id})</visible>
                </control>
                <control type="image">
                    <left>12</left>
                    <top>16</top>
                    <width>180</width>
                    <height>270</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
                </control>
            </focusedlayout>
        </control>
'''


# The person card ------------------------------------------------------------------------

PHOTO_W, PHOTO_H = 300, 450
TEXT_LEFT = LEFT + PHOTO_W + 64
QR_SIZE = 220
QR_LEFT = 1920 - LEFT - QR_SIZE
TEXT_WIDTH = QR_LEFT - 56 - TEXT_LEFT

person = window(
    '''    JellyELEC person card: someone from a title's Cast and crew. Generated by tools/cast_xml.py.
    Control IDs here must match the constants in resources/lib/person_card.py:
      500  the buttons: 501 Full filmography (with a TMDB key), 502 Look up details again
      510  their titles in your library
    Everything else is filled by person_card.py through window properties.''',
    500,
    backdrop() + f'''
        <!-- Their photo, or their initials when there's none -->
        <control type="image">
            <left>{LEFT}</left>
            <top>72</top>
            <width>{PHOTO_W}</width>
            <height>{PHOTO_H}</height>
            <colordiffuse>1FFFFFFF</colordiffuse>
            <texture diffuse="jellyelec-mask-poster.png">jellyelec-white.png</texture>
        </control>
        <control type="label">
            <left>{LEFT}</left>
            <top>72</top>
            <width>{PHOTO_W}</width>
            <height>{PHOTO_H}</height>
            <align>center</align>
            <aligny>center</aligny>
            <font>JE_Headline</font>
            <textcolor>{MUTED}</textcolor>
            <label>$INFO[Window.Property(initials)]</label>
            <visible>String.IsEmpty(Window.Property(photo))</visible>
        </control>
        <control type="image">
            <left>{LEFT}</left>
            <top>72</top>
            <width>{PHOTO_W}</width>
            <height>{PHOTO_H}</height>
            <aspectratio>scale</aspectratio>
            <fadetime>300</fadetime>
            <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(photo)]</texture>
        </control>
        <control type="image">
            <left>{LEFT - 8}</left>
            <top>64</top>
            <width>{PHOTO_W + 16}</width>
            <height>{PHOTO_H + 16}</height>
            <texture border="18">jellyelec-ring.png</texture>
            <colordiffuse>{PURPLE}</colordiffuse>
        </control>

        <!-- Who they are -->
''' + label(TEXT_LEFT, 78, TEXT_WIDTH, 30, "$INFO[Window.Property(kicker)]", font="JE_Kicker", colour=LILAC)
    + label(TEXT_LEFT, 110, TEXT_WIDTH, 72, "$INFO[Window.Property(name)]", font="JE_Headline", colour="FFFFFFFF")
    + label(TEXT_LEFT, 188, TEXT_WIDTH, 34, "$INFO[Window.Property(facts)]")
    + f'''        <control type="grouplist">
            <left>{TEXT_LEFT}</left>
            <top>236</top>
            <width>{TEXT_WIDTH}</width>
            <height>44</height>
            <orientation>horizontal</orientation>
            <itemgap>12</itemgap>
            <usecontrolcoords>true</usecontrolcoords>
''' + chip("$INFO[Window.Property(chip_job)]", "!String.IsEmpty(Window.Property(chip_job))", colour="FF7FD3F0", fill="3300A4DC")
    + chip("$INFO[Window.Property(chip_library)]", "!String.IsEmpty(Window.Property(chip_library))")
    + f'''        </control>

        <!-- Biography, and where it's from -->
        <control type="textbox">
            <left>{TEXT_LEFT}</left>
            <top>300</top>
            <width>{TEXT_WIDTH}</width>
            <height>192</height>
            <autoscroll delay="8000" time="4000" repeat="8000">true</autoscroll>
            <font>JE_Body</font>
            <textcolor>{SOFT}</textcolor>
            <label>$INFO[Window.Property(bio)]</label>
        </control>
''' + label(TEXT_LEFT, 500, TEXT_WIDTH, 28, "$INFO[Window.Property(bio_source)]", font="JE_Small", colour=MUTED)
    + f'''
        <!-- Buttons -->
        <control type="grouplist" id="500">
            <left>{TEXT_LEFT}</left>
            <top>548</top>
            <width>{TEXT_WIDTH + QR_SIZE}</width>
            <height>64</height>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
            <ondown>510</ondown>
''' + pill(501, "Full filmography", bold=True, visible="!String.IsEmpty(Window.Property(filmography))")
    + pill(502, "Look up details again")
    + '''        </control>

        <!-- Their IMDb page, for a phone -->
''' + qr(QR_LEFT, 80, QR_SIZE, ("$INFO[Window.Property(qr)]", "$INFO[Window.Property(qr_caption)]"), "Opens their page on your phone",
         "!String.IsEmpty(Window.Property(qr))")
    + f'''
        <!-- Their titles in your library -->
''' + label(LEFT, 650, 900, 40, "In your library", font="JE_Heading", colour=TEXT,
            extra="            <visible>Integer.IsGreater(Container(510).NumItems,0)</visible>\n")
    + poster_list(510, 690, onup=500)
    + hints("OK  Open title      Back  Close", top=1028),
)


# The full filmography ---------------------------------------------------------------------

TMDB_BADGE = 136  # wide enough for "TMDB" in JE_TitleSmall, with room either side
COLUMNS = 8
CELL_W = (1920 - 2 * LEFT + 24) // COLUMNS  # 213
CELL_H = 388
POSTER_W = CELL_W - 24
POSTER_H = POSTER_W * 3 // 2


def film_cell(focused):
    ring = f'''                <control type="image">
                    <left>4</left>
                    <top>0</top>
                    <width>{POSTER_W + 16}</width>
                    <height>{POSTER_H + 16}</height>
                    <texture border="18">jellyelec-ring.png</texture>
                    <colordiffuse>{PURPLE}</colordiffuse>
                    <visible>Control.HasFocus(700)</visible>
                </control>
''' if focused else ""
    owned = "String.IsEqual(ListItem.Property(owned),true)"
    return ring + f'''                <control type="image">
                    <left>12</left>
                    <top>8</top>
                    <width>{POSTER_W}</width>
                    <height>{POSTER_H}</height>
                    <colordiffuse>1FFFFFFF</colordiffuse>
                    <texture diffuse="jellyelec-mask-poster.png">jellyelec-white.png</texture>
                </control>
                <control type="textbox">
                    <left>26</left>
                    <top>{8 + POSTER_H - 120}</top>
                    <width>{POSTER_W - 28}</width>
                    <height>106</height>
                    <aligny>bottom</aligny>
                    <font>JE_LabelBold</font>
                    <textcolor>{MUTED}</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>String.IsEmpty(ListItem.Art(poster))</visible>
                </control>
                <control type="image">
                    <left>12</left>
                    <top>8</top>
                    <width>{POSTER_W}</width>
                    <height>{POSTER_H}</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
                    <visible>{owned}</visible>
                </control>
                <!-- Not in your library: dimmed -->
                <control type="image">
                    <left>12</left>
                    <top>8</top>
                    <width>{POSTER_W}</width>
                    <height>{POSTER_H}</height>
                    <aspectratio>scale</aspectratio>
                    <colordiffuse>{"C8FFFFFF" if focused else "8CFFFFFF"}</colordiffuse>
                    <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
                    <visible>!{owned}</visible>
                </control>
                <!-- In your library: a check in the corner, as for watched episodes -->
                <control type="image">
                    <left>{12 + POSTER_W - 50}</left>
                    <top>18</top>
                    <width>38</width>
                    <height>38</height>
                    <texture>jellyelec-icon-check-on.png</texture>
                    <colordiffuse>{BLUE}</colordiffuse>
                    <visible>{owned}</visible>
                </control>
                <control type="label">
                    <left>12</left>
                    <top>{8 + POSTER_H + 12}</top>
                    <width>{POSTER_W}</width>
                    <height>28</height>
                    <font>JE_Small</font>
                    <textcolor>{TEXT if focused else SOFT}</textcolor>
                    <label>$INFO[ListItem.Property(role)]</label>
                </control>
                <control type="label">
                    <left>12</left>
                    <top>{8 + POSTER_H + 40}</top>
                    <width>{POSTER_W}</width>
                    <height>28</height>
                    <font>JE_Small</font>
                    <textcolor>{MUTED}</textcolor>
                    <label>$INFO[ListItem.Property(year)]</label>
                </control>
'''


def filter_button(control_id):
    """A filter, white when it's the one showing."""
    return f'''            <control type="togglebutton" id="{control_id}">
                <width min="120" max="520">auto</width>
                <height>52</height>
                <textoffsetx>28</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_Label</font>
                <textcolor>{SOFT}</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="26" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="26" colordiffuse="24FFFFFF">jellyelec-pill.png</texturenofocus>
                <alttexturefocus border="26" colordiffuse="{BLUE}">jellyelec-pill.png</alttexturefocus>
                <alttexturenofocus border="26" colordiffuse="66FFFFFF">jellyelec-pill.png</alttexturenofocus>
                <usealttexture>String.IsEqual(Window.Property(filter),{control_id})</usealttexture>
                <label>$INFO[Window.Property(filter_{control_id})]</label>
                <altlabel>$INFO[Window.Property(filter_{control_id})]</altlabel>
                <ondown>700</ondown>
                <visible>!String.IsEmpty(Window.Property(filter_{control_id}))</visible>
            </control>
'''


filmography = window(
    '''    JellyELEC full filmography, from TMDB: everything someone has been in, with what's in your
    library ticked. Generated by tools/cast_xml.py. Control IDs here must match the constants in
    resources/lib/filmography.py:
      600  the filters: 601 All, 602 Films, 603 Series, 604 In your library
      700  the titles
    Everything else is filled by filmography.py through window properties.''',
    700,
    f'''        <control type="image">
            <left>{LEFT}</left>
            <top>52</top>
            <width>96</width>
            <height>96</height>
            <colordiffuse>1FFFFFFF</colordiffuse>
            <texture>jellyelec-mask-round.png</texture>
        </control>
        <control type="image">
            <left>{LEFT}</left>
            <top>52</top>
            <width>96</width>
            <height>96</height>
            <aspectratio>scale</aspectratio>
            <texture background="true" diffuse="jellyelec-mask-round.png">$INFO[Window.Property(photo)]</texture>
        </control>
        <control type="image">
            <left>{LEFT - 8}</left>
            <top>44</top>
            <width>112</width>
            <height>112</height>
            <texture>jellyelec-ring-round.png</texture>
            <colordiffuse>{PURPLE}</colordiffuse>
        </control>
''' + label(LEFT + 124, 62, 1000, 28, "Full filmography", font="JE_Kicker", colour=LILAC)
    + label(LEFT + 124, 88, 1100, 64, "$INFO[Window.Property(name)]", font="JE_Headline", colour="FFFFFFFF")
    + label(1000, 84, 1920 - LEFT - 1000 - TMDB_BADGE - 14, 32, "Data and images from", font="JE_Small", colour=MUTED,
            extra="            <align>right</align>\n")
    + f'''        <control type="button">
            <left>{1920 - LEFT - TMDB_BADGE}</left>
            <top>78</top>
            <width>{TMDB_BADGE}</width>
            <height>44</height>
            <align>center</align>
            <aligny>center</aligny>
            <font>JE_TitleSmall</font>
            <enable>false</enable>
            <disabledcolor>{TMDB_GREEN}</disabledcolor>
            <texturenofocus border="14" colordiffuse="{TMDB_NAVY}">jellyelec-pill.png</texturenofocus>
            <texturefocus border="14" colordiffuse="{TMDB_NAVY}">jellyelec-pill.png</texturefocus>
            <label>TMDB</label>
        </control>

        <control type="grouplist" id="600">
            <left>{LEFT}</left>
            <top>184</top>
            <width>{1920 - 2 * LEFT}</width>
            <height>52</height>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
            <ondown>700</ondown>
''' + "".join(filter_button(i) for i in (601, 602, 603, 604))
    + f'''        </control>

        <control type="panel" id="700">
            <left>{LEFT - 12}</left>
            <top>262</top>
            <width>{CELL_W * COLUMNS}</width>
            <height>{CELL_H * 2}</height>
            <onup>600</onup>
            <orientation>vertical</orientation>
            <scrolltime tween="cubic" easing="out">220</scrolltime>
            <itemlayout width="{CELL_W}" height="{CELL_H}">
{film_cell(False)}            </itemlayout>
            <focusedlayout width="{CELL_W}" height="{CELL_H}">
{film_cell(True)}            </focusedlayout>
        </control>
''' + label(LEFT, 262 + 120, 1920 - 2 * LEFT, 40, "$INFO[Window.Property(empty)]", font="JE_Heading", colour=MUTED,
            extra="            <align>center</align>\n")
    + label(LEFT, 1040, 1300, 30, "Ticked titles open their page in your library. The rest show where to watch them.",
            font="JE_Small", colour=MUTED)
    + hints("OK  Open      Back  Person card", top=1040),
)


# A title that isn't in your library -------------------------------------------------------

TITLE_POSTER_W, TITLE_POSTER_H = 340, 510
TITLE_LEFT = LEFT + TITLE_POSTER_W + 64
TITLE_WIDTH = 1920 - LEFT - TITLE_LEFT - 280  # clear of the QR code on the right


def provider_row(top, name, group_id):
    pills = "".join(chip(f"$INFO[Window.Property({group_id}_{i})]", f"!String.IsEmpty(Window.Property({group_id}_{i}))",
                         colour=TEXT, fill="2EFFFFFF", font="JE_LabelBold") for i in range(1, 9))
    return label(TITLE_LEFT, top + 8, 150, 30, name, font="JE_Small", colour=MUTED,
                 extra=f"            <visible>!String.IsEmpty(Window.Property({group_id}_1))</visible>\n") + f'''        <control type="grouplist">
            <left>{TITLE_LEFT + 150}</left>
            <top>{top}</top>
            <width>{TITLE_WIDTH - 150}</width>
            <height>44</height>
            <orientation>horizontal</orientation>
            <itemgap>12</itemgap>
            <usecontrolcoords>true</usecontrolcoords>
{pills}        </control>
'''


title_page = window(
    '''    JellyELEC page for a title that isn't in your library (from a full filmography): what it is,
    and where to watch it. Generated by tools/cast_xml.py. Control IDs here must match the
    constants in resources/lib/tmdb_title.py:
      800  the buttons: 801 Open on your phone
    Everything else is filled by tmdb_title.py through window properties.''',
    800,
    backdrop("4DFFFFFF") + f'''
        <control type="image">
            <left>{LEFT}</left>
            <top>96</top>
            <width>{TITLE_POSTER_W}</width>
            <height>{TITLE_POSTER_H}</height>
            <colordiffuse>1FFFFFFF</colordiffuse>
            <texture diffuse="jellyelec-mask-poster.png">jellyelec-white.png</texture>
        </control>
        <control type="image">
            <left>{LEFT}</left>
            <top>96</top>
            <width>{TITLE_POSTER_W}</width>
            <height>{TITLE_POSTER_H}</height>
            <aspectratio>scale</aspectratio>
            <fadetime>300</fadetime>
            <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[Window.Property(poster)]</texture>
        </control>

        <control type="grouplist">
            <left>{TITLE_LEFT}</left>
            <top>96</top>
            <width>{TITLE_WIDTH}</width>
            <height>44</height>
            <orientation>horizontal</orientation>
            <itemgap>16</itemgap>
            <usecontrolcoords>true</usecontrolcoords>
''' + chip("Not in your library", "true", colour="FFB8BAC6", fill="1FFFFFFF")
    + f'''            <control type="label">
                <width max="900">auto</width>
                <height>44</height>
                <aligny>center</aligny>
                <font>JE_Small</font>
                <textcolor>{MUTED}</textcolor>
                <label>$INFO[Window.Property(role)]</label>
            </control>
        </control>
''' + label(TITLE_LEFT, 154, TITLE_WIDTH, 72, "$INFO[Window.Property(title)]", font="JE_Headline", colour="FFFFFFFF")
    + label(TITLE_LEFT, 232, TITLE_WIDTH, 34, "$INFO[Window.Property(meta)]")
    + f'''        <control type="textbox">
            <left>{TITLE_LEFT}</left>
            <top>284</top>
            <width>{TITLE_WIDTH}</width>
            <height>160</height>
            <autoscroll delay="8000" time="4000" repeat="8000">true</autoscroll>
            <font>JE_Body</font>
            <textcolor>{SOFT}</textcolor>
            <label>$INFO[Window.Property(plot)]</label>
        </control>

        <!-- Where to watch it -->
''' + label(TITLE_LEFT, 470, 600, 36, "Available on", font="JE_Heading", colour=TEXT)
    + provider_row(516, "Stream", "stream")
    + provider_row(572, "Rent or buy", "buy")
    + label(TITLE_LEFT, 520, TITLE_WIDTH, 34, "$INFO[Window.Property(nowhere)]", font="JE_Label", colour=SOFT)
    + label(TITLE_LEFT, 630, TITLE_WIDTH, 28, "$INFO[Window.Property(providers_credit)]", font="JE_Small", colour=MUTED)
    + f'''
        <control type="grouplist" id="800">
            <left>{TITLE_LEFT}</left>
            <top>690</top>
            <width>{TITLE_WIDTH}</width>
            <height>64</height>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
''' + pill(801, "$INFO[Window.Property(qr_button)]", bold=True)
    + '''        </control>

''' + qr(1920 - LEFT - 240, 96, 240, ("$INFO[Window.Property(qr)]", "Scan for its TMDB page"),
         "Trailers, cast and more on your phone", "!String.IsEmpty(Window.Property(show_qr))")
    + label(LEFT, 1040, 1300, 30, "$INFO[Window.Property(credit)]", font="JE_Small", colour=MUTED)
    + hints("Back  Filmography", top=1040),
)


# The TMDB key screen ------------------------------------------------------------------------
# JE_Body lines are about 41 pixels apart, so its text boxes are sized in whole lines of that.

KEY_QR = 240

tmdb_key = window(
    '''    JellyELEC TMDB key: how to get a free key, and sending it from a phone. Generated by
    tools/cast_xml.py. Control IDs here must match the constants in resources/lib/tmdb_key.py:
      900  the buttons: 901 Type it instead, 902 Remove the key, 903 Done
    The status line and QR codes are filled by tmdb_key.py through window properties.''',
    900,
    # It opens over Settings as a dialog, so it paints its own background.
    f'''        <control type="image">
            <left>0</left>
            <top>0</top>
            <width>1920</width>
            <height>1080</height>
            <texture>jellyelec-white.png</texture>
            <colordiffuse>FF0B0C11</colordiffuse>
        </control>
'''
    + label(LEFT, 72, 1400, 72, "TMDB key", font="JE_Headline", colour="FFFFFFFF")
    + label(LEFT, 150, 1400, 34, "$INFO[Window.Property(current)]", font="JE_Label", colour=SOFT)
    + f'''        <control type="textbox">
            <left>{LEFT}</left>
            <top>216</top>
            <width>1100</width>
            <height>172</height>
            <font>JE_Body</font>
            <textcolor>{SOFT}</textcolor>
            <label>With a key, the person card adds a full filmography, bios and photos for everyone, and where to watch titles you don't have. TMDB's API is free for personal, non-commercial use, as long as TMDB is credited. Each household uses its own key: JellyELEC doesn't come with one.</label>
        </control>
        <control type="textbox">
            <left>{LEFT}</left>
            <top>408</top>
            <width>1100</width>
            <height>336</height>
            <font>JE_Body</font>
            <textcolor>{TEXT}</textcolor>
            <label>1.  Scan the first code, or go to themoviedb.org on any device, and sign up (it's free).[CR]2.  In your account's Settings, open API, ask for a Developer key, and accept the terms. For the application, say it's for JellyELEC, a personal media player.[CR]3.  Copy the API Read Access Token (or the shorter API Key).[CR]4.  Scan the second code and paste it there, or choose Type it instead (the shorter API Key is easier to type).</label>
        </control>
''' + label(LEFT, 760, 1400, 34, "$INFO[Window.Property(status)]", font="JE_LabelBold", colour=PURPLE)
    + f'''
        <control type="grouplist" id="900">
            <left>{LEFT}</left>
            <top>818</top>
            <width>1100</width>
            <height>64</height>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
''' + pill(901, "Type it instead") + pill(902, "Remove the key", visible="!String.IsEmpty(Window.Property(has_key))")
    + pill(903, "Done", bold=True)
    + '''        </control>

''' + qr(1300, 216, KEY_QR, ("$INFO[Window.Property(signup_qr)]", "1. Sign up at TMDB"), "themoviedb.org",
         "!String.IsEmpty(Window.Property(signup_qr))")
    + qr(1300 + KEY_QR + 60, 216, KEY_QR, ("$INFO[Window.Property(send_qr)]", "2. Send your key"),
         "From a phone on your home network", "!String.IsEmpty(Window.Property(send_qr))")
    + label(LEFT, 1020, 1680, 30, "This product uses the TMDB API but is not endorsed or certified by TMDB.",
            font="JE_Small", colour=MUTED),
)


def main():
    for name, text in (("jellyelec-person.xml", person), ("jellyelec-filmography.xml", filmography),
                       ("jellyelec-tmdbtitle.xml", title_page), ("jellyelec-tmdbkey.xml", tmdb_key)):
        (SKIN / name).write_text(text, encoding="utf-8")
        print(f"Wrote {SKIN / name}")


if __name__ == "__main__":
    main()
