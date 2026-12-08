"""Generates the search screen, jellyelec-search.xml.

Run from anywhere:  python3 tools/search_xml.py
"""

import pathlib

SKIN = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skins" / "Default" / "1080i"

BLUE = "FF00A4DC"
PURPLE = "FFAA5CC3"
KEYS_LEFT, KEYS_TOP, KEY_SIZE, KEY_COLUMNS, KEY_ROWS = 96, 236, 76, 6, 6
RESULTS_LEFT = 620


def pill_button(control_id, label, width_min):
    return f'''            <control type="button" id="{control_id}">
                <width min="{width_min}" max="300">auto</width>
                <height>56</height>
                <textoffsetx>28</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturefocus border="28" colordiffuse="{BLUE}">jellyelec-pill.png</texturefocus>
                <texturenofocus border="28" colordiffuse="17FFFFFF">jellyelec-pill.png</texturenofocus>
                <label>{label}</label>
                <onright>900</onright>
            </control>
'''


def card_labels(focused):
    return f'''                        <control type="label">
                            <left>14</left>
                            <top>240</top>
                            <width>380</width>
                            <height>30</height>
                            <font>JE_LabelBold</font>
                            <textcolor>{"FFF2F2F5" if focused else "FFD5D6DE"}</textcolor>
                            <label>$INFO[ListItem.Property(card_title)]</label>
                        </control>
                        <control type="label">
                            <left>14</left>
                            <top>270</top>
                            <width>380</width>
                            <height>28</height>
                            <font>JE_Small</font>
                            <textcolor>FF8D90A0</textcolor>
                            <label>$INFO[ListItem.Property(card_subtitle)]</label>
                        </control>
'''


def progress(focused):
    return f'''                        <control type="progress">
                            <left>24</left>
                            <top>218</top>
                            <width>360</width>
                            <height>6</height>
                            <texturebg colordiffuse="80000000">jellyelec-white.png</texturebg>
                            <midtexture colordiffuse="{PURPLE if focused else "FFD5D6DE"}">jellyelec-white.png</midtexture>
                            <info>ListItem.PercentPlayed</info>
                            <visible>Integer.IsGreater(ListItem.PercentPlayed,0)</visible>
                        </control>
'''


def poster_layout(row_id, focused):
    tag = "focusedlayout" if focused else "itemlayout"
    ring = f'''                        <control type="image">
                            <left>4</left>
                            <top>8</top>
                            <width>196</width>
                            <height>286</height>
                            <texture border="18">jellyelec-ring.png</texture>
                            <colordiffuse>{PURPLE}</colordiffuse>
                            <visible>Control.HasFocus({row_id})</visible>
                        </control>
''' if focused else ""
    dim = "" if focused else "\n                            <colordiffuse>D9FFFFFF</colordiffuse>"
    return f'''                    <{tag} width="204" height="306">
{ring}                        <control type="image">
                            <left>12</left>
                            <top>16</top>
                            <width>180</width>
                            <height>270</height>
                            <texture border="18">jellyelec-chip.png</texture>
                        </control>
                        <control type="label">
                            <left>24</left>
                            <top>16</top>
                            <width>156</width>
                            <height>270</height>
                            <align>center</align>
                            <aligny>center</aligny>
                            <wrapmultiline>true</wrapmultiline>
                            <font>JE_Label</font>
                            <textcolor>FF8D90A0</textcolor>
                            <label>$INFO[ListItem.Label]</label>
                            <visible>String.IsEmpty(ListItem.Art(poster))</visible>
                        </control>
                        <control type="image">
                            <left>12</left>
                            <top>16</top>
                            <width>180</width>
                            <height>270</height>
                            <aspectratio>scale</aspectratio>{dim}
                            <texture background="true" diffuse="jellyelec-mask-poster.png">$INFO[ListItem.Art(poster)]</texture>
                        </control>
                    </{tag}>
'''


def landscape_layout(row_id, focused):
    tag = "focusedlayout" if focused else "itemlayout"
    ring = f'''                        <control type="image">
                            <left>4</left>
                            <top>8</top>
                            <width>400</width>
                            <height>232</height>
                            <texture border="18">jellyelec-ring.png</texture>
                            <colordiffuse>{PURPLE}</colordiffuse>
                            <visible>Control.HasFocus({row_id})</visible>
                        </control>
''' if focused else ""
    dim = "" if focused else "\n                            <colordiffuse>D9FFFFFF</colordiffuse>"
    return f'''                    <{tag} width="408" height="306">
{ring}                        <control type="image">
                            <left>12</left>
                            <top>16</top>
                            <width>384</width>
                            <height>216</height>
                            <texture border="18">jellyelec-chip.png</texture>
                        </control>
                        <control type="image">
                            <left>12</left>
                            <top>16</top>
                            <width>384</width>
                            <height>216</height>
                            <aspectratio>scale</aspectratio>{dim}
                            <texture background="true" diffuse="jellyelec-mask-landscape.png">$INFO[ListItem.Art(landscape)]</texture>
                        </control>
{progress(focused)}{card_labels(focused)}                    </{tag}>
'''


def channel_layout(row_id, focused):
    """A channel or programme: its picture with the channel's logo in the corner, or the logo
    on a tile, as in Home's Recent channels."""
    tag = "focusedlayout" if focused else "itemlayout"
    ring = f'''                        <control type="image">
                            <left>4</left>
                            <top>8</top>
                            <width>400</width>
                            <height>232</height>
                            <texture border="18">jellyelec-ring.png</texture>
                            <colordiffuse>{PURPLE}</colordiffuse>
                            <visible>Control.HasFocus({row_id})</visible>
                        </control>
''' if focused else ""
    dim = "" if focused else "\n                                <colordiffuse>D9FFFFFF</colordiffuse>"
    return f'''                    <{tag} width="408" height="306">
{ring}                        <control type="image">
                            <left>12</left>
                            <top>16</top>
                            <width>384</width>
                            <height>216</height>
                            <texture border="18">jellyelec-chip.png</texture>
                        </control>
                        <control type="image">
                            <left>92</left>
                            <top>54</top>
                            <width>224</width>
                            <height>140</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Art(thumb)]</texture>
                            <visible>String.IsEmpty(ListItem.Art(landscape))</visible>
                        </control>
                        <control type="group">
                            <visible>!String.IsEmpty(ListItem.Art(landscape))</visible>
                            <control type="image">
                                <left>12</left>
                                <top>16</top>
                                <width>384</width>
                                <height>216</height>
                                <aspectratio>scale</aspectratio>{dim}
                                <texture background="true" diffuse="jellyelec-mask-landscape.png">$INFO[ListItem.Art(landscape)]</texture>
                            </control>
                            <control type="image">
                                <left>24</left>
                                <top>144</top>
                                <width>112</width>
                                <height>64</height>
                                <texture border="18">jellyelec-chip.png</texture>
                                <visible>!String.IsEmpty(ListItem.Art(thumb))</visible>
                            </control>
                            <control type="image">
                                <left>32</left>
                                <top>152</top>
                                <width>96</width>
                                <height>48</height>
                                <aspectratio>keep</aspectratio>
                                <texture background="true">$INFO[ListItem.Art(thumb)]</texture>
                            </control>
                        </control>
{progress(focused)}{card_labels(focused)}                    </{tag}>
'''


def person_layout(row_id, focused):
    tag = "focusedlayout" if focused else "itemlayout"
    ring = f'''                        <control type="image">
                            <left>12</left>
                            <top>6</top>
                            <width>196</width>
                            <height>196</height>
                            <texture>jellyelec-ring-round.png</texture>
                            <colordiffuse>{PURPLE}</colordiffuse>
                            <visible>Control.HasFocus({row_id})</visible>
                        </control>
''' if focused else ""
    dim = "" if focused else "\n                            <colordiffuse>D9FFFFFF</colordiffuse>"
    return f'''                    <{tag} width="220" height="306">
{ring}                        <control type="image">
                            <left>20</left>
                            <top>14</top>
                            <width>180</width>
                            <height>180</height>
                            <colordiffuse>1FFFFFFF</colordiffuse>
                            <texture>jellyelec-mask-round.png</texture>
                        </control>
                        <control type="label">
                            <left>20</left>
                            <top>14</top>
                            <width>180</width>
                            <height>180</height>
                            <align>center</align>
                            <aligny>center</aligny>
                            <font>JE_Heading</font>
                            <textcolor>FF8D90A0</textcolor>
                            <label>$INFO[ListItem.Property(initials)]</label>
                            <visible>String.IsEmpty(ListItem.Art(thumb))</visible>
                        </control>
                        <control type="image">
                            <left>20</left>
                            <top>14</top>
                            <width>180</width>
                            <height>270</height>
                            <aspectratio>scale</aspectratio>{dim}
                            <texture background="true" diffuse="jellyelec-mask-headshot.png">$INFO[ListItem.Art(thumb)]</texture>
                        </control>
                        <control type="label">
                            <left>4</left>
                            <top>210</top>
                            <width>212</width>
                            <height>30</height>
                            <align>center</align>
                            <font>{"JE_LabelBold" if focused else "JE_Label"}</font>
                            <textcolor>{"FFF2F2F5" if focused else "FFD5D6DE"}</textcolor>
                            <label>$INFO[ListItem.Label]</label>
                        </control>
                    </{tag}>
'''


def row(row_id, heading, layout):
    return f'''            <control type="group">
                <width>1300</width>
                <height>350</height>
                <visible>Integer.IsGreater(Container({row_id}).NumItems,0)</visible>
                <control type="label">
                    <left>36</left>
                    <top>0</top>
                    <width>900</width>
                    <height>40</height>
                    <font>JE_Heading</font>
                    <textcolor>FFF2F2F5</textcolor>
                    <label>{heading}$INFO[Container({row_id}).NumItems,  ·  ]</label>
                </control>
                <control type="list" id="{row_id}">
                    <onleft>800</onleft>
                    <left>24</left>
                    <top>40</top>
                    <width>1276</width>
                    <height>306</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">220</scrolltime>
{layout(row_id, False)}{layout(row_id, True)}                </control>
            </control>
'''


def badge(number):
    return f'''                <control type="button">
                    <width min="44" max="420">auto</width>
                    <height>36</height>
                    <textoffsetx>12</textoffsetx>
                    <align>center</align>
                    <aligny>center</aligny>
                    <font>JE_Kicker</font>
                    <textcolor>FFF2F2F5</textcolor>
                    <disabledcolor>FFF2F2F5</disabledcolor>
                    <texturenofocus border="10" colordiffuse="99F2F2F5">jellyelec-badge.png</texturenofocus>
                    <texturefocus border="10" colordiffuse="99F2F2F5">jellyelec-badge.png</texturefocus>
                    <enable>false</enable>
                    <label>$INFO[Window.Property(strip_badge_{number})]</label>
                    <visible>!String.IsEmpty(Window.Property(strip_badge_{number}))</visible>
                </control>
'''


ANY_RESULTS = " | ".join(f"Integer.IsGreater(Container({row_id}).NumItems,0)" for row_id in (910, 920, 930, 940, 950))

keys_width = KEY_SIZE * KEY_COLUMNS
xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC search: a letter keyboard on the left, and results in rows on the right, with a
    slim strip above them describing the focused result. Generated by tools/search_xml.py.
    Control IDs here must match the constants in resources/lib/search.py:
      800  the keyboard (a-z, 0-9)
      810  Space, Delete and Clear (811-813)
      820  recent searches
      900  the stack of result rows: 910 Movies, 920 Shows, 930 Episodes, 940 People, 950 Live TV
    The query, the strip and the messages are filled by search.py through window properties.
-->
<window>
    <defaultcontrol always="true">800</defaultcontrol>
    <backgroundcolor>0xFF0B0C11</backgroundcolor>
    <controls>

        <!-- Fanart of the focused result, faint behind the results -->
        <control type="image">
            <left>{RESULTS_LEFT}</left>
            <top>0</top>
            <width>{1920 - RESULTS_LEFT}</width>
            <height>760</height>
            <aspectratio>scale</aspectratio>
            <colordiffuse>66FFFFFF</colordiffuse>
            <fadetime>400</fadetime>
            <texture background="true">$INFO[Window.Property(strip_backdrop)]</texture>
        </control>
        <control type="image">
            <left>{RESULTS_LEFT}</left>
            <top>0</top>
            <width>{1920 - RESULTS_LEFT}</width>
            <height>760</height>
            <texture>jellyelec-fade-left.png</texture>
        </control>
        <control type="image">
            <left>0</left>
            <top>420</top>
            <width>1920</width>
            <height>342</height>
            <texture>jellyelec-fade-bottom.png</texture>
        </control>

        <!-- Keyboard side -->
        <control type="label">
            <left>96</left>
            <top>48</top>
            <width>456</width>
            <height>64</height>
            <aligny>center</aligny>
            <font>JE_TitleSmall</font>
            <textcolor>FFF2F2F5</textcolor>
            <label>Search</label>
        </control>
        <control type="image">
            <left>96</left>
            <top>140</top>
            <width>{keys_width}</width>
            <height>64</height>
            <texture border="32">jellyelec-pill.png</texture>
            <colordiffuse>1AFFFFFF</colordiffuse>
        </control>
        <control type="label">
            <left>128</left>
            <top>140</top>
            <width>{keys_width - 64}</width>
            <height>64</height>
            <aligny>center</aligny>
            <font>JE_Label</font>
            <textcolor>FFF2F2F5</textcolor>
            <label>$INFO[Window.Property(query_display)]</label>
            <visible>!String.IsEmpty(Window.Property(query))</visible>
        </control>
        <control type="label">
            <left>128</left>
            <top>140</top>
            <width>{keys_width - 64}</width>
            <height>64</height>
            <aligny>center</aligny>
            <font>JE_Label</font>
            <textcolor>FF8D90A0</textcolor>
            <label>Movies, shows, people, channels</label>
            <visible>String.IsEmpty(Window.Property(query))</visible>
        </control>

        <control type="panel" id="800">
            <left>{KEYS_LEFT}</left>
            <top>{KEYS_TOP}</top>
            <width>{keys_width}</width>
            <height>{KEY_SIZE * KEY_ROWS}</height>
            <orientation>vertical</orientation>
            <onright>900</onright>
            <ondown>810</ondown>
            <scrolltime>0</scrolltime>
            <itemlayout width="{KEY_SIZE}" height="{KEY_SIZE}">
                <control type="label">
                    <left>0</left>
                    <top>0</top>
                    <width>{KEY_SIZE}</width>
                    <height>{KEY_SIZE}</height>
                    <align>center</align>
                    <aligny>center</aligny>
                    <font>JE_Heading</font>
                    <textcolor>FFD5D6DE</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
            </itemlayout>
            <focusedlayout width="{KEY_SIZE}" height="{KEY_SIZE}">
                <control type="image">
                    <left>6</left>
                    <top>6</top>
                    <width>{KEY_SIZE - 12}</width>
                    <height>{KEY_SIZE - 12}</height>
                    <texture border="32">jellyelec-pill.png</texture>
                    <colordiffuse>{BLUE}</colordiffuse>
                    <visible>Control.HasFocus(800)</visible>
                </control>
                <control type="label">
                    <left>0</left>
                    <top>0</top>
                    <width>{KEY_SIZE}</width>
                    <height>{KEY_SIZE}</height>
                    <align>center</align>
                    <aligny>center</aligny>
                    <font>JE_Heading</font>
                    <textcolor>FFFFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
            </focusedlayout>
        </control>

        <control type="grouplist" id="810">
            <left>96</left>
            <top>{KEYS_TOP + KEY_SIZE * KEY_ROWS + 20}</top>
            <width>{keys_width}</width>
            <height>56</height>
            <orientation>horizontal</orientation>
            <itemgap>10</itemgap>
            <onup>800</onup>
            <ondown>820</ondown>
{pill_button(811, "Space", 150)}{pill_button(812, "Delete", 130)}{pill_button(813, "Clear", 120)}        </control>

        <!-- Recent searches -->
        <control type="group">
            <visible>Integer.IsGreater(Container(820).NumItems,0)</visible>
            <control type="label">
                <left>96</left>
                <top>{KEYS_TOP + KEY_SIZE * KEY_ROWS + 100}</top>
                <width>{keys_width}</width>
                <height>32</height>
                <font>JE_Small</font>
                <textcolor>FF8D90A0</textcolor>
                <label>Recent</label>
            </control>
            <control type="list" id="820">
                <left>84</left>
                <top>{KEYS_TOP + KEY_SIZE * KEY_ROWS + 136}</top>
                <width>{keys_width + 24}</width>
                <height>216</height>
                <orientation>vertical</orientation>
                <onup>810</onup>
                <onright>900</onright>
                <itemlayout width="{keys_width + 24}" height="54">
                    <control type="label">
                        <left>12</left>
                        <top>0</top>
                        <width>{keys_width}</width>
                        <height>54</height>
                        <aligny>center</aligny>
                        <font>JE_Label</font>
                        <textcolor>FFD5D6DE</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                </itemlayout>
                <focusedlayout width="{keys_width + 24}" height="54">
                    <control type="image">
                        <left>0</left>
                        <top>2</top>
                        <width>{keys_width + 24}</width>
                        <height>50</height>
                        <texture border="25">jellyelec-pill.png</texture>
                        <colordiffuse>{BLUE}</colordiffuse>
                        <visible>Control.HasFocus(820)</visible>
                    </control>
                    <control type="label">
                        <left>24</left>
                        <top>0</top>
                        <width>{keys_width - 24}</width>
                        <height>54</height>
                        <aligny>center</aligny>
                        <font>JE_Label</font>
                        <textcolor>FFFFFFFF</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                </focusedlayout>
            </control>
        </control>

        <!-- The strip: the focused result's title, details and badges -->
        <control type="label">
            <left>{RESULTS_LEFT + 36}</left>
            <top>84</top>
            <width>1200</width>
            <height>56</height>
            <aligny>center</aligny>
            <font>JE_TitleSmall</font>
            <shadowcolor>B3000000</shadowcolor>
            <textcolor>FFF2F2F5</textcolor>
            <label>$INFO[Window.Property(strip_title)]</label>
        </control>
        <control type="grouplist">
            <left>{RESULTS_LEFT + 36}</left>
            <top>148</top>
            <width>1200</width>
            <height>40</height>
            <orientation>horizontal</orientation>
            <itemgap>16</itemgap>
            <control type="label">
                <width>auto</width>
                <height>40</height>
                <aligny>center</aligny>
                <font>JE_Label</font>
                <shadowcolor>B3000000</shadowcolor>
                <textcolor>FFD5D6DE</textcolor>
                <label>$INFO[Window.Property(strip_meta)]</label>
                <visible>!String.IsEmpty(Window.Property(strip_meta))</visible>
            </control>
            <control type="label">
                <width>auto</width>
                <height>40</height>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <shadowcolor>B3000000</shadowcolor>
                <textcolor>FFF2F2F5</textcolor>
                <label>$INFO[Window.Property(strip_media)]</label>
                <visible>!String.IsEmpty(Window.Property(strip_media))</visible>
            </control>
        </control>
        <control type="grouplist">
            <left>{RESULTS_LEFT + 36}</left>
            <top>198</top>
            <width>1200</width>
            <height>36</height>
            <orientation>horizontal</orientation>
            <itemgap>10</itemgap>
{"".join(badge(number) for number in range(1, 5))}        </control>

        <!-- What to do, or why nothing came back -->
        <control type="label">
            <left>{RESULTS_LEFT + 36}</left>
            <top>300</top>
            <width>1200</width>
            <height>40</height>
            <font>JE_Label</font>
            <textcolor>FF8D90A0</textcolor>
            <label>$INFO[Window.Property(message)]</label>
            <visible>!({ANY_RESULTS})</visible>
        </control>

        <!-- Results: one row per kind, empty rows hidden; the focused row slides into view -->
        <control type="grouplist" id="900">
            <left>{RESULTS_LEFT}</left>
            <top>270</top>
            <width>1300</width>
            <height>810</height>
            <orientation>vertical</orientation>
            <itemgap>0</itemgap>
            <onleft>800</onleft>
            <scrolltime tween="cubic" easing="out">220</scrolltime>
{row(910, "Movies", poster_layout)}{row(920, "Shows", poster_layout)}{row(930, "Episodes", landscape_layout)}{row(940, "People", person_layout)}{row(950, "Live TV", channel_layout)}        </control>

    </controls>
</window>
'''

(SKIN / "jellyelec-search.xml").write_text(xml)
print("Wrote jellyelec-search.xml")
