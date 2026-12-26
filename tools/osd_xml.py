"""Generates the player windows JellyELEC copies into the skin (skin_patch/): the seek bar
(DialogSeekBar.xml, which also holds the Sound view, from sound_xml.py), the OSD
(VideoOSD.xml), the full-screen video window (VideoFullScreen.xml) and the top bar overlay
(Custom_1109_TopBarOverlay.xml, the badge card).

Run from anywhere:  python3 tools/osd_xml.py
"""

import pathlib

import sound_xml

SKIN_PATCH = pathlib.Path(__file__).resolve().parent.parent / "script.jellyelec" / "resources" / "skin_patch"

P = "Window(Home).Property(script.jellyelec.osd_{})"
REQ = "SetProperty(script.jellyelec.request,{},home)"
# Which OSD button opened a panel, so the OSD comes back on it when the panel closes (playback.py).
RETURN = "SetProperty(script.jellyelec.osd_return,{},home)"
# Back on Player info while Kodi's stats show hides them, rather than closing the OSD.
INFO_BACK = ("\n                <onback condition=\"Window.IsVisible(playerprocessinfo)\">"
             "Dialog.Close(playerprocessinfo)</onback>")

def label(left, top, width, text, font, colour, visible=None, align=None, aligny=None, height=40):
    extra = ""
    if align:
        extra += f"\n            <align>{align}</align>"
    if aligny:
        extra += f"\n            <aligny>{aligny}</aligny>"
    vis = f"\n            <visible>{visible}</visible>" if visible else ""
    return f'''        <control type="label">
            <left>{left}</left>
            <top>{top}</top>
            <width>{width}</width>
            <height>{height}</height>{extra}
            <font>{font}</font>
            <shadowcolor>E6000000</shadowcolor>
            <textcolor>{colour}</textcolor>
            <label>{text}</label>{vis}
        </control>'''

def badge(n):
    return f'''            <control type="button">
                <width min="44" max="420">auto</width>
                <height>36</height>
                <textoffsetx>12</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_Kicker</font>
                <textcolor>FFF2F2F5</textcolor>
                <disabledcolor>FFF2F2F5</disabledcolor>
                <texturenofocus border="10">jellyelec-badge-filled.png</texturenofocus>
                <texturefocus border="10">jellyelec-badge-filled.png</texturefocus>
                <enable>false</enable>
                <label>$INFO[{P.format(f"badge_{n}")}]</label>
                <visible>!String.IsEmpty({P.format(f"badge_{n}")})</visible>
            </control>'''

LIVE = f"!String.IsEmpty({P.format('live')})"
NOT_LIVE = f"String.IsEmpty({P.format('live')})"
SEGMENTS = 40

CINEMA = f"!String.IsEmpty({P.format('cinema')})"
NO_CINEMA = f"String.IsEmpty({P.format('cinema')})"

# The Jellyfin web style player controls (player_controls.py says when): everything but Live TV,
# which keeps the JellyELEC style for its programme bar and Return to live.
WEB = f"String.IsEqual({P.format('web')},true) + {NOT_LIVE}"
NOT_WEB = f"![{WEB}]"


def live_segment(n):
    left = 96 + round(1728 * (n - 1) / SEGMENTS)
    width = 96 + round(1728 * n / SEGMENTS) - left
    return f'''        <control type="image">
            <left>{left}</left>
            <top>830</top>
            <width>{width}</width>
            <height>8</height>
            <texture>jellyelec-white.png</texture>
            <colordiffuse>FF00A4DC</colordiffuse>
            <visible>!String.IsEmpty({P.format(f"segment_{n}")})</visible>
        </control>'''

live_bar = "\n".join(live_segment(n) for n in range(1, SEGMENTS + 1))

has_title = f"!String.IsEmpty({P.format('title')})"
no_title = f"String.IsEmpty({P.format('title')})"
has_logo = f"!String.IsEmpty({P.format('logo')})"
no_logo = f"String.IsEmpty({P.format('logo')})"

# When the seek bar itself shows: while seeking or paused, just after a skip, and under the OSD,
# but not while one of JellyELEC's panels or Kodi's player process info is up.
SEEK_BAR_SHOWN = (f"[Player.Seeking | Player.DisplayAfterSeek | Player.Paused | Player.Forwarding | Player.Rewinding"
                  f" | Player.ShowInfo | Window.IsActive(videoosd)] + String.IsEmpty({P.format('panel')})"
                  f" + !Window.IsVisible(playerprocessinfo)")

# The Jellyfin web style seek bar ---------------------------------------------------------

BAR_LEFT, BAR_RIGHT, BAR_TOP, BAR_HEIGHT = 200, 1720, 959, 6
PREVIEW_SLOTS = 11
PREVIEW_W, PREVIEW_H = 420, 236


def preview_card(slot):
    """The chapter preview while seeking: the chapter's picture from Jellyfin, its name and the
    time, above the bar near where the seek will land (one of PREVIEW_SLOTS places along it,
    which player_controls.py picks)."""
    centre = BAR_LEFT + round((BAR_RIGHT - BAR_LEFT) * slot / (PREVIEW_SLOTS - 1))
    left = min(max(centre - PREVIEW_W // 2, 36), 1920 - 36 - PREVIEW_W)
    top = BAR_TOP - 24 - PREVIEW_H
    return f'''        <control type="group">
            <left>{left}</left>
            <top>{top}</top>
            <visible>String.IsEqual({P.format("preview_slot")},{slot})</visible>
            <control type="image">
                <left>0</left>
                <top>0</top>
                <width>{PREVIEW_W}</width>
                <height>{PREVIEW_H}</height>
                <texture diffuse="jellyelec-mask-landscape.png">jellyelec-white.png</texture>
                <colordiffuse>FF000000</colordiffuse>
            </control>
            <control type="image">
                <left>0</left>
                <top>0</top>
                <width>{PREVIEW_W}</width>
                <height>{PREVIEW_H}</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="jellyelec-mask-landscape.png">$INFO[{P.format("preview_image")}]</texture>
            </control>
            <control type="image">
                <left>0</left>
                <top>{PREVIEW_H - 120}</top>
                <width>{PREVIEW_W}</width>
                <height>120</height>
                <texture diffuse="jellyelec-mask-landscape.png">jellyelec-fade-bottom.png</texture>
            </control>
{label(16, PREVIEW_H - 92, PREVIEW_W - 32, f"$INFO[{P.format('preview_name')}]", "JE_Light", "FFD5D6DE", height=34)}
{label(16, PREVIEW_H - 58, PREVIEW_W - 32, f"$INFO[{P.format('preview_time')}]", "JE_LabelBold", "FFFFFFFF", height=44)}
        </control>'''


def ranges(top, height, info, left_texture, mid_texture, colour):
    return f'''        <control type="ranges">
            <left>{BAR_LEFT}</left>
            <top>{top}</top>
            <width>{BAR_RIGHT - BAR_LEFT}</width>
            <height>{height}</height>
            <texturebg>-</texturebg>
            <lefttexture colordiffuse="{colour}">{left_texture}</lefttexture>
            <midtexture colordiffuse="{colour}">{mid_texture}</midtexture>
            <righttexture>-</righttexture>
            <info>{info}</info>
        </control>'''


web_seek_bar = f'''        <!-- The seek bar, Jellyfin web style: a shade up from the bottom, the time and length
             either side of a thin bar with the chapters marked on it, and the credits in purple;
             while seeking, the chapter there, with its picture -->
        <control type="group">
            <visible>[{SEEK_BAR_SHOWN}] + {WEB}</visible>
            <animation effect="fade" time="200">Visible</animation>
            <animation effect="fade" time="200">Hidden</animation>
        <control type="image">
            <left>0</left>
            <top>760</top>
            <width>1920</width>
            <height>320</height>
            <texture>jellyelec-fade-bottom.png</texture>
            <colordiffuse>E6FFFFFF</colordiffuse>
        </control>
{label(36, 900, 600, "PAUSED", "JE_Kicker", "FF00A4DC", "Player.Paused + !Window.IsActive(videoosd)", height=36)}
{label(24, BAR_TOP - 17, BAR_LEFT - 48, "$INFO[Player.Time]", "JE_Light", "FFF2F2F5", "!Player.Seeking", align="right", aligny="center")}
{label(24, BAR_TOP - 17, BAR_LEFT - 48, "$INFO[Player.SeekTime]", "JE_Light", "FF00A4DC", "Player.Seeking", align="right", aligny="center")}
        <control type="progress">
            <left>{BAR_LEFT}</left>
            <top>{BAR_TOP}</top>
            <width>{BAR_RIGHT - BAR_LEFT}</width>
            <height>{BAR_HEIGHT}</height>
            <texturebg colordiffuse="47FFFFFF">jellyelec-white.png</texturebg>
            <midtexture colordiffuse="FF00A4DC">jellyelec-white.png</midtexture>
            <info>Player.Progress</info>
        </control>
        <!-- The credits, from where they start to the end (player_controls.py), then the chapters -->
{ranges(BAR_TOP, BAR_HEIGHT, P.format("credits"), "-", "jellyelec-white.png", "99C88BDC")}
{ranges(BAR_TOP - 8, BAR_HEIGHT + 16, "Player.Chapters", "jellyelec-osd-tick.png", "-", "FFFFFFFF")}
{ranges(BAR_TOP - 10, BAR_HEIGHT + 20, P.format("credits"), "jellyelec-osd-tick-credits.png", "-", "FFC88BDC")}
{label(BAR_RIGHT + 24, BAR_TOP - 17, 180, "$INFO[Player.Duration]", "JE_Light", "FFF2F2F5", aligny="center")}
        <control type="group">
            <!-- player_controls.py fills it in while seeking, and while the seek bar has focus -->
            <visible>!String.IsEmpty({P.format("preview_name")})</visible>
            <animation effect="fade" time="150">Visible</animation>
            <animation effect="fade" time="200">Hidden</animation>
{chr(10).join(preview_card(slot) for slot in range(PREVIEW_SLOTS))}
        </control>
        </control>
'''

seekbar = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's seek bar, in place of the skin's own (JellyELEC copies it in; see skin_patch.py).
    Kodi shows it over full-screen video while seeking or paused, just after a skip, and under
    the OSD. The title's logo, name and badges come from properties JellyELEC sets on the home
    window while it plays something (osd_info.py); for anything else, Kodi's own title shows.
    For Live TV it shows the programme instead: its own progress, time left, Ends at, and how
    far behind live a rewind has left you.
    Hidden while one of JellyELEC's panels (chapters, audio, subtitles) is open, and while
    Kodi's player process info (the OSD's Player info) is showing, which sits in the same place.
    The window also holds the Sound view (sound_view.py, tools/sound_xml.py), and stays open
    while it's on: keys pressed while it shows still reach the player.
-->
<window>
    <visible>Window.IsActive(fullscreenvideo) + [[{SEEK_BAR_SHOWN}] | {sound_xml.SOUND_ON}]</visible>
    <animation effect="fade" time="200">WindowOpen</animation>
    <animation effect="fade" time="200">WindowClose</animation>
    <controls>

{sound_xml.controls()}
        <!-- The seek bar itself, JellyELEC style -->
        <control type="group">
            <visible>[{SEEK_BAR_SHOWN}] + {NOT_WEB}</visible>
            <animation effect="fade" time="200">Visible</animation>
            <animation effect="fade" time="200">Hidden</animation>

        <!-- Darkens the bottom of the picture: a fade down to the logo, then nearly solid behind
             the progress and the times, so they read over bright scenes. It stops above the
             OSD's buttons; the OSD darkens behind them itself (this window can draw over it). -->
        <control type="image">
            <left>0</left>
            <top>400</top>
            <width>1920</width>
            <height>400</height>
            <texture>jellyelec-fade-bottom.png</texture>
        </control>
        <control type="image">
            <left>0</left>
            <top>799</top>
            <width>1920</width>
            <height>111</height>
            <texture>jellyelec-white.png</texture>
            <colordiffuse>F00B0C11</colordiffuse>
        </control>

{label(96, 572, 600, "PAUSED", "JE_Kicker", "FF00A4DC", "Player.Paused", height=36)}

        <!-- Clear logo, or the title -->
        <control type="image">
            <left>96</left>
            <top>612</top>
            <width>560</width>
            <height>136</height>
            <aspectratio align="left" aligny="bottom">keep</aspectratio>
            <texture background="true">$INFO[{P.format("logo")}]</texture>
            <visible>{has_logo} + {NOT_LIVE}</visible>
        </control>
{label(96, 612, 1400, f"$INFO[{P.format('title')}]", "JE_TitleSmall", "FFF2F2F5", f"{no_logo} + {has_title}", aligny="bottom", height=136)}
{label(96, 612, 1400, "$INFO[VideoPlayer.Title]", "JE_TitleSmall", "FFF2F2F5", f"{no_logo} + {no_title}", aligny="bottom", height=136)}

        <!-- Live TV: the channel's logo, smaller, with the programme's title under it -->
        <control type="image">
            <left>96</left>
            <top>612</top>
            <width>360</width>
            <height>82</height>
            <aspectratio align="left" aligny="bottom">keep</aspectratio>
            <texture background="true">$INFO[{P.format("logo")}]</texture>
            <visible>{has_logo} + {LIVE}</visible>
        </control>
{label(96, 698, 1400, f"$INFO[{P.format('title')}]", "JE_TitleSmall", "FFF2F2F5", f"{has_logo} + {LIVE}", aligny="center", height=56)}

        <!-- S1 E2 · Name, or year · rating; then the badges -->
        <control type="grouplist">
            <left>96</left>
            <top>764</top>
            <width>1728</width>
            <height>40</height>
            <orientation>horizontal</orientation>
            <itemgap>16</itemgap>
            <control type="label">
                <width>auto</width>
                <height>40</height>
                <aligny>center</aligny>
                <font>JE_Label</font>
                <shadowcolor>E6000000</shadowcolor>
                <textcolor>FFD5D6DE</textcolor>
                <label>$INFO[{P.format("subtitle")}]</label>
                <visible>!String.IsEmpty({P.format("subtitle")})</visible>
            </control>
{chr(10).join(badge(n) for n in range(1, 5))}
        </control>

        <!-- Progress: the video's, or for Live TV the programme's (segments JellyELEC fills in) -->
        <control type="group">
            <visible>{LIVE}</visible>
            <control type="image">
                <left>96</left>
                <top>830</top>
                <width>1728</width>
                <height>8</height>
                <texture>jellyelec-white.png</texture>
                <colordiffuse>40FFFFFF</colordiffuse>
            </control>
{live_bar}
        </control>
        <control type="progress">
            <left>96</left>
            <top>830</top>
            <width>1728</width>
            <height>8</height>
            <texturebg colordiffuse="40FFFFFF">jellyelec-white.png</texturebg>
            <midtexture colordiffuse="FF00A4DC">jellyelec-white.png</midtexture>
            <info>Player.Progress</info>
            <visible>{NOT_LIVE}</visible>
        </control>

        <!-- The time (or, while seeking, where the seek will land); the chapter; Ends at and length -->
{label(96, 852, 500, "$INFO[Player.Time]", "JE_LabelBold", "FFF2F2F5", f"!Player.Seeking + {NOT_LIVE}")}
{label(96, 852, 500, "$INFO[Player.SeekTime]", "JE_LabelBold", "FF00A4DC", f"Player.Seeking + {NOT_LIVE}")}
{label(560, 852, 800, "Chapter $INFO[Player.Chapter] of $INFO[Player.ChapterCount]", "JE_Label", "FFD5D6DE", f"Integer.IsGreater(Player.ChapterCount,1) + {NOT_LIVE}", align="center")}
{label(1224, 852, 600, "$INFO[Player.FinishTime,Ends at ,  ·  ]$INFO[Player.Duration]", "JE_Label", "FFD5D6DE", NOT_LIVE, align="right")}

        <!-- Live TV: how far into the programme; how far behind live (after a rewind); time left and Ends at -->
{label(96, 852, 500, f"$INFO[{P.format('live_left')}]", "JE_LabelBold", "FFF2F2F5", LIVE)}
{label(560, 852, 800, f"$INFO[{P.format('behind')}]", "JE_LabelBold", "FF00A4DC", LIVE, align="center")}
{label(1024, 852, 800, f"$INFO[{P.format('live_right')}]", "JE_Label", "FFD5D6DE", LIVE, align="right")}

        </control>

{web_seek_bar}
    </controls>
</window>
'''

BUTTONS = [
    # id, name, icon, actions, visible
    (101, "Chapters", "chapters", [RETURN.format(101), REQ.format("chapters"), "Dialog.Close(videoosd)"], "Integer.IsGreater(Player.ChapterCount,1)"),
    (102, "Back 10 seconds", "back", ["Seek(-10)"], "String.IsEmpty(Window(Home).Property(script.jellyelec.osd_live))"),
    (109, "Back 30 seconds", "back30", ["Seek(-30)"], "!String.IsEmpty(Window(Home).Property(script.jellyelec.osd_live))"),
    (103, None, None, ["PlayerControl(Play)"], None),
    (104, "Forward 30 seconds", "forward", ["Seek(30)"], "String.IsEmpty(Window(Home).Property(script.jellyelec.osd_live))"),
    (110, "Return to live", "live", [REQ.format("golive")], "!String.IsEmpty(Window(Home).Property(script.jellyelec.osd_live))"),
    (105, "Audio", "audio", [RETURN.format(105), REQ.format("audio"), "Dialog.Close(videoosd)"], None),
    (106, "Subtitles", "subtitles", [RETURN.format(106), REQ.format("subtitles"), "Dialog.Close(videoosd)"], None),
    (107, "Player info", "info", None, None),
    # The Sound view (sound_view.py), with it on in Settings.
    (111, "Sound", "sound", [REQ.format("sound"), "Dialog.Close(videoosd)"],
     "!String.IsEmpty(Window(Home).Property(script.jellyelec.sound_enabled))"),
    (108, "Stop", "stop", ["PlayerControl(Stop)"], None),
]

# Player info opens signde PPI (script.signde.tinyppi) when it's installed, as p3i's skin does:
# its overlay takes over, and the OSD closes. Otherwise it toggles Kodi's player process info (the
# video and Dolby Vision pipeline's stats); the OSD stays open underneath, with focus still on
# Player info, so OK hides the stats again (as does JellyELEC's key map), and closing the OSD
# closes them too.
SIGNDE_PPI = "System.HasAddon(script.signde.tinyppi) + System.AddonIsEnabled(script.signde.tinyppi)"
PROCESS_INFO = [
    (SIGNDE_PPI, "RunScript(script.signde.tinyppi)"),
    (SIGNDE_PPI, "Dialog.Close(videoosd)"),
    (f"![{SIGNDE_PPI}] + Window.IsVisible(playerprocessinfo)", "Dialog.Close(playerprocessinfo)"),
    (f"![{SIGNDE_PPI}] + !Window.IsVisible(playerprocessinfo)", "ActivateWindow(playerprocessinfo)"),
]

def button(cid, icon, actions, visible, on_icon=None, selected=None):
    on_icon = on_icon or icon
    if actions is None:
        onclicks = INFO_BACK + "".join(f'\n                <onclick condition="{condition}">{action}</onclick>'
                                       for condition, action in PROCESS_INFO)
    else:
        onclicks = "".join(f"\n                <onclick>{action}</onclick>" for action in actions)
    sel = f"\n                <selected>{selected}</selected>" if selected else ""
    vis = f"\n                <visible>{visible}</visible>" if visible else ""
    return f'''            <control type="radiobutton" id="{cid}">
                <width>80</width>
                <height>80</height>
                <label></label>
                <texturefocus>jellyelec-osd-button-focus.png</texturefocus>
                <texturenofocus>jellyelec-osd-button.png</texturenofocus>
                <radioposx>20</radioposx>
                <radioposy>20</radioposy>
                <radiowidth>40</radiowidth>
                <radioheight>40</radioheight>
                <textureradioonfocus>jellyelec-osd-{on_icon}.png</textureradioonfocus>
                <textureradioonnofocus colordiffuse="FFFFFFFF">jellyelec-osd-{on_icon}.png</textureradioonnofocus>
                <textureradioofffocus>jellyelec-osd-{icon}.png</textureradioofffocus>
                <textureradiooffnofocus colordiffuse="FFFFFFFF">jellyelec-osd-{icon}.png</textureradiooffnofocus>{sel}{onclicks}{vis}
            </control>'''

buttons = []
for cid, name, icon, actions, visible in BUTTONS:
    if cid == 103:
        # Play/Pause: shows Play while paused, Pause while playing.
        buttons.append(button(cid, "pause", actions, visible, on_icon="play", selected="Player.Paused"))
    else:
        buttons.append(button(cid, icon, actions, visible))

names = [(101, "Chapters"), (102, "Back 10 seconds"), (109, "Back 30 seconds"), (104, "Forward 30 seconds"),
         (110, "Return to live"), (105, "Audio"),
         (106, "Subtitles"), (107, "Player info"), (111, "Sound"), (108, "Stop")]
name_labels = "\n".join(label(560, 1018, 800, text, "JE_Label", "FFF2F2F5",
                              f"Control.HasFocus({cid}) + !Window.IsVisible(playerprocessinfo)", align="center", height=40)
                        for cid, text in names)
name_labels += "\n" + label(560, 1018, 800, "Play", "JE_Label", "FFF2F2F5", "Control.HasFocus(103) + Player.Paused", align="center", height=40)
name_labels += "\n" + label(560, 1018, 800, "Pause", "JE_Label", "FFF2F2F5", "Control.HasFocus(103) + !Player.Paused", align="center", height=40)

WEB_BUTTONS_LEFT = [
    # id, icon, actions, visible
    (212, "back30", ["Seek(-30)"], None),
    (202, "back", ["Seek(-10)"], None),
    (203, None, ["PlayerControl(Play)"], None),
    (204, "forward10", ["Seek(10)"], None),
    (213, "forward", ["Seek(30)"], None),
]
# Down from the buttons: About, an unseen button whose focus shows the title's details and plot.
ABOUT_STOP = 260

# The seek bar, as a stop above the buttons: Left and Right there jump a chapter back or on,
# and the chapter preview shows (player_controls.py).
SEEK_STOP = 250
CHAPTER_ACTIONS = ("Action(ChapterOrBigStepBack)", "Action(ChapterOrBigStepForward)")
HAS_CHAPTERS = "Integer.IsGreater(Player.ChapterCount,1)"
WEB_BUTTONS_RIGHT = [
    (201, "chapters", [RETURN.format(201), REQ.format("chapters"), "Dialog.Close(videoosd)"], "Integer.IsGreater(Player.ChapterCount,1)"),
    (205, "audio", [RETURN.format(205), REQ.format("audio"), "Dialog.Close(videoosd)"], None),
    (206, "subtitles", [RETURN.format(206), REQ.format("subtitles"), "Dialog.Close(videoosd)"], None),
    (209, "sound", [REQ.format("sound"), "Dialog.Close(videoosd)"],
     "!String.IsEmpty(Window(Home).Property(script.jellyelec.sound_enabled))"),
    (207, "info", None, None),
    (208, "stop", ["PlayerControl(Stop)"], None),
]


WEB_ROW_LEFT, WEB_ROW_WIDTH, WEB_GAP, WEB_BUTTON = 36, 1848, 10, 72


def web_button(cid, icon, actions, visible, on_icon=None, selected=None):
    """A round button, Jellyfin web style: just the icon, until focused, when it sits in a dark
    circle and turns blue."""
    on_icon = on_icon or icon
    if actions is None:
        onclicks = INFO_BACK + "".join(f'\n                <onclick condition="{condition}">{action}</onclick>'
                                       for condition, action in PROCESS_INFO)
    else:
        onclicks = "".join(f"\n                <onclick>{action}</onclick>" for action in actions)
    sel = f"\n                <selected>{selected}</selected>" if selected else ""
    vis = f"\n                <visible>{visible}</visible>" if visible else ""
    return f'''            <control type="radiobutton" id="{cid}">
                <width>72</width>
                <height>72</height>
                <label></label>
                <texturefocus>jellyelec-osd-web-focus.png</texturefocus>
                <texturenofocus>-</texturenofocus>
                <radioposx>18</radioposx>
                <radioposy>18</radioposy>
                <radiowidth>36</radiowidth>
                <radioheight>36</radioheight>
                <textureradioonfocus colordiffuse="FF00A4DC">jellyelec-osd-{on_icon}.png</textureradioonfocus>
                <textureradioonnofocus colordiffuse="FFF2F2F5">jellyelec-osd-{on_icon}.png</textureradioonnofocus>
                <textureradioofffocus colordiffuse="FF00A4DC">jellyelec-osd-{icon}.png</textureradioofffocus>
                <textureradiooffnofocus colordiffuse="FFF2F2F5">jellyelec-osd-{icon}.png</textureradiooffnofocus>{sel}{onclicks}{vis}
            </control>'''


def web_buttons(entries):
    out = []
    for cid, icon, actions, visible in entries:
        if cid == 203:
            out.append(web_button(cid, "pause", actions, visible, on_icon="play", selected="Player.Paused"))
        else:
            out.append(web_button(cid, icon, actions, visible))
    return "\n".join(out)


osd = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's OSD, in place of the skin's own (JellyELEC copies it in; see skin_patch.py).
    Generated by tools/osd_xml.py. Opened with OK during full-screen video; the seek bar
    (DialogSeekBar.xml) shows with it.

    Two styles (Settings > Picture and Sound > Player controls; player_controls.py):
    JellyELEC: a row of ringed buttons along the bottom, left to right Chapters (when the file
    has them), back 10 seconds, Play/Pause, forward 30 seconds, Audio, Subtitles, Player info,
    Sound (the Sound view, when it's on in Settings) and Stop, with the focused one's name
    under them. For Live TV, back 30 seconds and Return to live take the place of the skips.
    Jellyfin web: the title and clock along the top; along the bottom, back 10 seconds,
    previous chapter, Play/Pause, next chapter, forward 30 seconds and Ends at on the left,
    Chapters, Audio, Subtitles, Sound, Player info and Stop on the right; the focused one in a
    dark circle, its icon blue. Live TV always has the JellyELEC style.

    Chapters, Audio, Subtitles, Sound and Return to live ask JellyELEC to do it (key_requests.py).
    Player info opens signde PPI when it's installed; otherwise it shows Kodi's player process
    info over the OSD, and OK hides it again.
    While an episode's intro plays, a Skip intro button sits top right (Up from the buttons);
    while Cinema mode plays a trailer, Watch later, Next trailer and Skip to the feature do.
-->
<window>
    <defaultcontrol always="true">103</defaultcontrol>
    <!-- While Cinema mode plays a trailer, OK opens the OSD on Skip to the feature -->
    <onload condition="{CINEMA} + {NOT_WEB}">SetFocus(132)</onload>
    <onload condition="{CINEMA} + {WEB}">SetFocus(135)</onload>
    <!-- The Jellyfin web style starts on its own Play/Pause -->
    <onload condition="{WEB} + {NO_CINEMA}">SetFocus(203)</onload>
    <!-- Above the seek bar, which is open at the same time -->
    <zorder>2</zorder>
    <animation effect="fade" time="200">WindowOpen</animation>
    <animation effect="fade" time="200">WindowClose</animation>
    <!-- Player info's stats go when the OSD does -->
    <onunload>Dialog.Close(playerprocessinfo)</onunload>
    <controls>

        <!-- The JellyELEC style's clock, top right, with a little shade behind it, and its dark
             backing behind the buttons, continuing the seek bar's -->
        <control type="group">
            <visible>{NOT_WEB}</visible>
        <control type="image">
            <left>1120</left>
            <top>0</top>
            <width>800</width>
            <height>200</height>
            <texture flipy="true">jellyelec-fade-bottom.png</texture>
            <colordiffuse>B3FFFFFF</colordiffuse>
        </control>
{label(1530, 40, 294, "$INFO[System.Time]", "JE_Clock", "FFF2F2F5", align="right", aligny="center", height=64)}
        <control type="image">
            <left>0</left>
            <top>910</top>
            <width>1920</width>
            <height>170</height>
            <texture>jellyelec-white.png</texture>
            <colordiffuse>F00B0C11</colordiffuse>
        </control>
        </control>

        <!-- The Jellyfin web style's top: a shade, the title and the clock -->
        <control type="group">
            <visible>{WEB}</visible>
        <control type="image">
            <left>0</left>
            <top>0</top>
            <width>1920</width>
            <height>180</height>
            <texture flipy="true">jellyelec-fade-bottom.png</texture>
            <colordiffuse>BFFFFFFF</colordiffuse>
        </control>
        <!-- The clear logo, or the title when there's none -->
        <control type="image">
            <left>48</left>
            <top>28</top>
            <width>560</width>
            <height>110</height>
            <aspectratio align="left" aligny="top">keep</aspectratio>
            <texture background="true">$INFO[{P.format("logo")}]</texture>
            <visible>{has_logo} + {NO_CINEMA}</visible>
        </control>
{label(48, 32, 1300, f"$INFO[{P.format('title')}]$INFO[{P.format('subtitle')},[COLOR FFB7B9C6]  ·  ,[/COLOR]]", "JE_LightLarge", "FFF2F2F5", f"{no_logo} + {NO_CINEMA}", aligny="center", height=56)}
{label(1460, 32, 412, "$INFO[System.Time]", "JE_LightLarge", "FFF2F2F5", align="right", aligny="center", height=56)}
        </control>

        <!-- Cinema mode, while a trailer plays: whose trailer it is, top left, and Watch later
             (its film goes on the list), Next trailer and Skip to the feature, top right (Up
             from the buttons) -->
        <control type="label">
            <left>64</left>
            <top>48</top>
            <width>900</width>
            <height>56</height>
            <aligny>center</aligny>
            <font>JE_LabelBold</font>
            <shadowcolor>E6000000</shadowcolor>
            <textcolor>FFE2CBEA</textcolor>
            <label>CINEMA MODE  [COLOR FFD5D6DE]·  $INFO[{P.format("cinema")}][/COLOR]</label>
            <visible>{CINEMA}</visible>
        </control>
        <control type="grouplist" id="130">
            <left>1024</left>
            <top>120</top>
            <width>800</width>
            <height>64</height>
            <orientation>horizontal</orientation>
            <align>right</align>
            <itemgap>16</itemgap>
            <ondown condition="{NOT_WEB}">100</ondown>
            <ondown condition="{WEB}">200</ondown>
            <visible>{CINEMA}</visible>
            <control type="button" id="133">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32" colordiffuse="FF00A4DC">jellyelec-pill.png</texturefocus>
                <label>Watch later</label>
                <visible>{NOT_WEB}</visible>
                <onclick>{REQ.format("cinemalater")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
            <control type="button" id="131">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32" colordiffuse="FF00A4DC">jellyelec-pill.png</texturefocus>
                <label>Next trailer</label>
                <visible>{NOT_WEB}</visible>
                <onclick>{REQ.format("cinemanext")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
            <control type="button" id="132">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32" colordiffuse="FF00A4DC">jellyelec-pill.png</texturefocus>
                <label>Skip to the feature</label>
                <visible>{NOT_WEB}</visible>
                <onclick>{REQ.format("cinemaskip")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
            <!-- The same, in the Jellyfin web style's dark focus -->
            <control type="button" id="136">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FF00A4DC</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32">jellyelec-focus-pill.png</texturefocus>
                <label>Watch later</label>
                <visible>{WEB}</visible>
                <onclick>{REQ.format("cinemalater")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
            <control type="button" id="134">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FF00A4DC</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32">jellyelec-focus-pill.png</texturefocus>
                <label>Next trailer</label>
                <visible>{WEB}</visible>
                <onclick>{REQ.format("cinemanext")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
            <control type="button" id="135">
                <width min="200" max="400">auto</width>
                <height>64</height>
                <textoffsetx>30</textoffsetx>
                <align>center</align>
                <aligny>center</aligny>
                <font>JE_LabelBold</font>
                <textcolor>FFD5D6DE</textcolor>
                <focusedcolor>FF00A4DC</focusedcolor>
                <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
                <texturefocus border="32">jellyelec-focus-pill.png</texturefocus>
                <label>Skip to the feature</label>
                <visible>{WEB}</visible>
                <onclick>{REQ.format("cinemaskip")}</onclick>
                <onclick>Dialog.Close(videoosd)</onclick>
            </control>
        </control>

        <!-- Skip intro, while an episode's intro plays (Up from the buttons) -->
        <control type="button" id="120">
            <left>1584</left>
            <top>120</top>
            <width>240</width>
            <height>64</height>
            <align>center</align>
            <aligny>center</aligny>
            <font>JE_LabelBold</font>
            <textcolor>FFD5D6DE</textcolor>
            <focusedcolor>FFFFFFFF</focusedcolor>
            <texturenofocus border="32" colordiffuse="40FFFFFF">jellyelec-pill.png</texturenofocus>
            <texturefocus border="32" colordiffuse="FF00A4DC">jellyelec-pill.png</texturefocus>
            <label>Skip intro</label>
            <ondown condition="{NOT_WEB}">100</ondown>
            <ondown condition="{WEB}">200</ondown>
            <onclick>{REQ.format("skipintro")}</onclick>
            <onclick>Dialog.Close(videoosd)</onclick>
            <visible>!String.IsEmpty({P.format("skip_intro")})</visible>
        </control>

        <!-- The JellyELEC style's buttons, and the focused one's name -->
        <control type="group">
            <visible>{NOT_WEB}</visible>
        <control type="grouplist" id="100">
            <left>96</left>
            <top>918</top>
            <width>1728</width>
            <height>80</height>
            <orientation>horizontal</orientation>
            <align>center</align>
            <itemgap>24</itemgap>
            <onup condition="{CINEMA}">130</onup>
            <onup condition="{NO_CINEMA}">120</onup>
{chr(10).join(buttons)}
        </control>
{name_labels}
        </control>

        <!-- The Jellyfin web style's buttons: skips and chapters round Play/Pause, then Ends at,
             on the left; the rest on the right -->
        <control type="group">
            <visible>{WEB}</visible>
        <!-- One unbroken row for all of them, from the left: Kodi won't move focus across a
             gap in a row, so the playing buttons and the rest sit side by side. Ends at sits
             at the right end. -->
        <control type="grouplist" id="200">
            <left>{WEB_ROW_LEFT}</left>
            <top>984</top>
            <width>{WEB_ROW_WIDTH}</width>
            <height>72</height>
            <orientation>horizontal</orientation>
            <itemgap>{WEB_GAP}</itemgap>
            <onup>{SEEK_STOP}</onup>
            <ondown>{ABOUT_STOP}</ondown>
{web_buttons(WEB_BUTTONS_LEFT)}
{web_buttons(WEB_BUTTONS_RIGHT)}
        </control>
{label(WEB_ROW_LEFT + WEB_ROW_WIDTH - 600, 984, 600, "$INFO[Player.FinishTime,Ends at ,]", "JE_Light", "FFD5D6DE", align="right", aligny="center", height=72)}

        <!-- About (Down from the buttons): the title's details and plot in a panel over the
             picture, while an unseen button below the buttons has focus. Up goes back. -->
        <control type="button" id="{ABOUT_STOP}">
            <left>36</left>
            <top>1064</top>
            <width>200</width>
            <height>8</height>
            <texturefocus>-</texturefocus>
            <texturenofocus>-</texturenofocus>
            <label></label>
            <onup>200</onup>
            <ondown>200</ondown>
        </control>
        <control type="group">
            <left>36</left>
            <top>560</top>
            <visible>Control.HasFocus({ABOUT_STOP})</visible>
            <animation effect="fade" time="150">Visible</animation>
            <animation effect="fade" time="150">Hidden</animation>
            <control type="image">
                <left>0</left>
                <top>0</top>
                <width>1200</width>
                <height>356</height>
                <texture border="16">jellyelec-box.png</texture>
                <colordiffuse>EB07080C</colordiffuse>
            </control>
{label(36, 24, 1128, f"$INFO[{P.format('title')}]", "JE_LightLarge", "FFFFFFFF", aligny="center", height=52)}
{label(36, 80, 1128, f"$INFO[{P.format('about')}]", "JE_Light", "FFB7B9C6", aligny="center", height=36)}
            <control type="textbox">
                <left>36</left>
                <top>128</top>
                <width>1128</width>
                <height>204</height>
                <font>JE_Light</font>
                <textcolor>FFD5D6DE</textcolor>
                <autoscroll delay="5000" time="2500" repeat="4000">true</autoscroll>
                <label>$INFO[{P.format('plot')}]</label>
            </control>
        </control>

        <!-- The seek bar as a stop (Up from the buttons): an unseen button over it. Left and
             Right jump a chapter; a soft glow shows it has focus. Up goes on to Skip
             intro or the Cinema mode buttons, when they're there. -->
        <control type="image">
            <left>176</left>
            <top>936</top>
            <width>1568</width>
            <height>52</height>
            <texture border="26" colordiffuse="2E00A4DC">jellyelec-pill.png</texture>
            <visible>Control.HasFocus({SEEK_STOP})</visible>
        </control>
        <control type="button" id="{SEEK_STOP}">
            <left>200</left>
            <top>944</top>
            <width>1520</width>
            <height>36</height>
            <texturefocus>-</texturefocus>
            <texturenofocus>-</texturenofocus>
            <label></label>
            <onleft>{CHAPTER_ACTIONS[0]}</onleft>
            <onright>{CHAPTER_ACTIONS[1]}</onright>
            <ondown>203</ondown>
            <onup condition="{CINEMA}">130</onup>
            <onup condition="!{CINEMA} + !String.IsEmpty({P.format("skip_intro")})">120</onup>
        </control>
        </control>

        <!-- While the stats show: how to hide them -->
{label(560, 1018, 800, "OK hides player info", "JE_Label", "FFF2F2F5", f"Window.IsVisible(playerprocessinfo) + {NOT_WEB}", align="center", height=40)}
{label(560, 920, 800, "OK hides player info", "JE_Label", "FFF2F2F5", f"Window.IsVisible(playerprocessinfo) + {WEB}", align="center", height=40)}

    </controls>
</window>
'''
# The media badge card shown when playback starts (start_card.py) --------------------------

S = "Window(Home).Property(script.jellyelec.startcard_{})"
CARD_SHOWN = f"!String.IsEmpty({S.format('show')})"
# The card is a dialog of its own over the video (the full-screen video window's own controls
# don't show on p3i), open while this holds: hidden while the OSD or player info is up.
CARD_VISIBLE = (f"Window.IsActive(fullscreenvideo) + {CARD_SHOWN} + !Window.IsVisible(videoosd)"
                " + !Window.IsVisible(playerprocessinfo)")
# The card's widths; start_card.CARD_WIDTHS has the same.
CARD_WIDTHS = (560, 640, 720, 800, 880, 960, 1040, 1200)
CARD_HEIGHT = 268
CARD_BADGES = 5
BADGE_TEXTURES = (
    ("hdr", "jellyelec-startcard-badge-hdr.png", "FFF2F2F5"),
    ("immersive", "jellyelec-startcard-badge-immersive.png", "FFF2F2F5"),
    ("", "jellyelec-startcard-badge.png", "FFF2F2F5"),
)


def card_background(width):
    return f'''            <control type="image">
                <width>{width}</width>
                <height>{CARD_HEIGHT}</height>
                <texture border="24">jellyelec-startcard.png</texture>
                <visible>String.IsEqual({S.format('width')},{width})</visible>
            </control>'''


def card_badge(n, kind, texture, colour):
    kind_test = (f"String.IsEmpty({S.format(f'kind_{n}')})" if not kind
                 else f"String.IsEqual({S.format(f'kind_{n}')},{kind})")
    return f'''                <control type="button">
                    <width min="68" max="520">auto</width>
                    <height>60</height>
                    <textoffsetx>24</textoffsetx>
                    <align>center</align>
                    <aligny>center</aligny>
                    <font>JE_Kicker</font>
                    <textcolor>{colour}</textcolor>
                    <disabledcolor>{colour}</disabledcolor>
                    <texturenofocus border="22">{texture}</texturenofocus>
                    <texturefocus border="22">{texture}</texturefocus>
                    <enable>false</enable>
                    <label>$INFO[{S.format(f'badge_{n}')}]</label>
                    <visible>!String.IsEmpty({S.format(f'badge_{n}')}) + {kind_test}</visible>
                    <animation type="WindowOpen">
                        <effect type="fade" start="0" end="100" time="300" delay="{500 + 140 * n}"/>
                        <effect type="slide" start="-28,0" end="0,0" time="400" delay="{500 + 140 * n}" tween="cubic" easing="out"/>
                    </animation>
                </control>'''


card_backgrounds = "\n".join(card_background(width) for width in CARD_WIDTHS)
card_badges = "\n".join(card_badge(n, kind, texture, colour)
                        for n in range(1, CARD_BADGES + 1) for kind, texture, colour in BADGE_TEXTURES)
LOGO = P.format("logo")
start_card = f'''        <control type="group">
            <left>96</left>
            <top>56</top>
            <!-- Fades out when its time is up (start_card.py then closes it) -->
            <animation effect="fade" start="100" end="0" time="500" condition="!String.IsEmpty({S.format('fade')})">Conditional</animation>
{card_backgrounds}
            <control type="image">
                <left>16</left>
                <top>28</top>
                <width>6</width>
                <height>{CARD_HEIGHT - 56}</height>
                <texture>jellyelec-startcard-accent.png</texture>
            </control>
            <control type="image">
                <left>44</left>
                <top>26</top>
                <width>380</width>
                <height>96</height>
                <aspectratio align="left" aligny="center">keep</aspectratio>
                <texture background="true">$INFO[{LOGO}]</texture>
                <visible>!String.IsEmpty({LOGO})</visible>
                <animation effect="fade" start="0" end="100" time="400" delay="200" type="WindowOpen"/>
            </control>
            <control type="label">
                <left>44</left>
                <top>26</top>
                <width>{CARD_WIDTHS[0] - 88}</width>
                <height>96</height>
                <aligny>center</aligny>
                <font>JE_Headline</font>
                <textcolor>FFF2F2F5</textcolor>
                <label>$INFO[{P.format("title")}]</label>
                <visible>String.IsEmpty({LOGO})</visible>
                <animation effect="fade" start="0" end="100" time="400" delay="200" type="WindowOpen"/>
            </control>
            <control type="label">
                <left>44</left>
                <top>128</top>
                <width>{CARD_WIDTHS[0] - 88}</width>
                <height>32</height>
                <font>JE_Small</font>
                <textcolor>FFD5D6DE</textcolor>
                <label>$INFO[{P.format("subtitle")}]</label>
                <animation effect="fade" start="0" end="100" time="400" delay="350" type="WindowOpen"/>
            </control>
            <control type="grouplist">
                <left>32</left>
                <top>160</top>
                <width>1200</width>
                <height>60</height>
                <orientation>horizontal</orientation>
                <itemgap>-12</itemgap>
                <usecontrolcoords>false</usecontrolcoords>
{card_badges}
            </control>
            <control type="label">
                <left>44</left>
                <top>222</top>
                <width>1100</width>
                <height>32</height>
                <font>JE_Small</font>
                <textcolor>FFA6A8B5</textcolor>
                <label>$INFO[{S.format("meta")}]</label>
                <animation effect="fade" start="0" end="100" time="400" delay="{500 + 140 * (CARD_BADGES + 1)}" type="WindowOpen"/>
            </control>
        </control>'''

fullscreen = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    JellyELEC's full-screen video window, in place of the skin's (JellyELEC copies it in; see
    skin_patch.py). The skin's own showed a bar of its own at the top whenever the seek bar or
    OSD was up; JellyELEC's seek bar (DialogSeekBar.xml) and OSD (VideoOSD.xml) say it all, so
    this only shows when the video is buffering, and the zoom and aspect messages Kodi writes
    into labels 10 to 12 when the view mode changes.
-->
<window>
    <controls>
        <control type="group">
            <left>96</left>
            <top>40</top>
            <control type="label" id="10">
                <top>0</top>
                <width>1200</width>
                <height>40</height>
                <font>JE_LabelBold</font>
                <shadowcolor>E6000000</shadowcolor>
                <textcolor>FFF2F2F5</textcolor>
            </control>
            <control type="label" id="11">
                <top>40</top>
                <width>1200</width>
                <height>36</height>
                <font>JE_Small</font>
                <shadowcolor>E6000000</shadowcolor>
                <textcolor>FFD5D6DE</textcolor>
            </control>
            <control type="label" id="12">
                <top>76</top>
                <width>1200</width>
                <height>36</height>
                <font>JE_Small</font>
                <shadowcolor>E6000000</shadowcolor>
                <textcolor>FFD5D6DE</textcolor>
            </control>
        </control>
        <control type="group">
            <visible>Player.Caching</visible>
            <control type="image">
                <left>1460</left>
                <top>40</top>
                <width>400</width>
                <height>64</height>
                <texture border="32">jellyelec-pill.png</texture>
                <colordiffuse>E60B0C11</colordiffuse>
            </control>
{label(1460, 40, 400, "Buffering…  $INFO[Player.CacheLevel]%", "JE_Label", "FFF2F2F5", align="center", aligny="center", height=64)}
        </control>
    </controls>
</window>
'''
topbar = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
    In place of Estuary's top bar overlay (JellyELEC copies it in; see skin_patch.py), which
    showed the clear logo, chapter, clock and Ends at along the top whenever the seek bar was
    up. JellyELEC's seek bar shows all of that itself, so this window shows JellyELEC's media
    badge card instead, for a few seconds when a title starts or resumes (start_card.py). It
    opens and closes by itself, and has nothing to focus, so the remote's keys pass it by.
-->
<window type="dialog" id="1109">
    <visible>{CARD_VISIBLE}</visible>
    <animation type="WindowOpen">
        <effect type="fade" start="0" end="100" time="400"/>
        <effect type="slide" start="-40,0" end="0,0" time="500" tween="cubic" easing="out"/>
    </animation>
    <animation effect="fade" start="100" end="0" time="300" type="WindowClose"/>
    <controls>
{start_card}
    </controls>
</window>
'''
for name, body in (("Custom_1109_TopBarOverlay.xml", topbar), ("VideoFullScreen.xml", fullscreen),
                   ("DialogSeekBar.xml", seekbar), ("VideoOSD.xml", osd)):
    (SKIN_PATCH / name).write_text(body)
    print(f"Wrote {name}")
