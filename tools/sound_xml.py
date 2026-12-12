"""The Sound view's part of the seek bar window (DialogSeekBar.xml, written by osd_xml.py),
from the layouts in sound_room.py.

It only holds the view's pieces: its panel, the room's drawing, its words, and a pool of
speaker and object images, which sound_view.py moves and lights while a film plays.

It lives in the seek bar's window, kept open while the view is on, rather than a window of its
own: Kodi passes keys pressed while the seek bar shows on to the full-screen player, so the
remote's seek, pause and the rest keep working. A window of its own would take them.

After changing sound_room.LAYOUTS, run tools/osd_xml.py, then tools/make_textures.py for the
room textures.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "script.jellyelec" / "resources" / "lib"))

import sound_room  # noqa: E402

P = "Window(Home).Property(script.jellyelec.sound_{})"
# The view is on.
SOUND_ON = f"!String.IsEmpty({P.format('mode')})"
# The pools: as many speakers and objects as the view can show. sound_view.py has the same.
SPEAKERS = 26
OBJECTS = 16
SPEAKER_GLOW, SPEAKER_DOT, SPEAKER_NAME = 2000, 2100, 2200
OBJECT_DOT, OBJECT_SHADOW = 3000, 3100


# The pool's controls start off screen and are shown, placed and hidden by sound_view.py. They
# have no <visible> of their own: a skin condition would override the add-on's setVisible.
OFF_SCREEN = -200


def image(control_id, texture, extra=""):
    id_attribute = f' id="{control_id}"' if control_id else ""
    return f'''        <control type="image"{id_attribute}>
            <left>{OFF_SCREEN}</left>
            <top>{OFF_SCREEN}</top>
            <width>1</width>
            <height>1</height>
            <texture>{texture}</texture>{extra}
        </control>'''


def label(left, top, width, height, text, font, colour, align="left"):
    return f'''            <control type="label">
                <left>{left}</left>
                <top>{top}</top>
                <width>{width}</width>
                <height>{height}</height>
                <align>{align}</align>
                <aligny>center</aligny>
                <font>{font}</font>
                <textcolor>{colour}</textcolor>
                <label>{text}</label>
            </control>'''


def layout_group(name, places, big):
    left, top, width, height = places["panel"]
    room_left, room_top, room_width, room_height = places["room"]
    title_font, words_font = ("JE_Heading", "JE_Label") if big else ("JE_LabelBold", "JE_Small")
    return f'''        <!-- The {name} layout -->
        <control type="group">
            <visible>String.IsEqual({P.format("mode")},{name})</visible>
            <control type="image">
                <left>{left}</left>
                <top>{top}</top>
                <width>{width}</width>
                <height>{height}</height>
                <texture border="28">jellyelec-sound-panel.png</texture>
            </control>
            <control type="image">
                <left>{room_left}</left>
                <top>{room_top}</top>
                <width>{room_width}</width>
                <height>{room_height}</height>
                <texture>jellyelec-sound-room-{name}.png</texture>
            </control>
{label(left + 24, top + 14, 200 if not big else 260, 40, "Sound", title_font, "FFF2F2F5")}
{label(left + (110 if not big else 150), top + 14, width - (134 if not big else 174), 40,
       f"$INFO[{P.format('format')}]", words_font, "FF8BE0FF")}
{label(left + 24, top + height - 52, width - 48, 36, f"$INFO[{P.format('summary')}]", words_font, "FFA6A8B5")}
{label(left + 24, top + height - 52, width - 48, 36, f"$INFO[{P.format('note')}]", words_font, "FFA6A8B5", align="right")}
        </control>'''


def controls():
    """The view's controls, for the seek bar window: hidden unless the view is on, and while
    the OSD is up."""
    groups = "\n".join(layout_group(name, places, name == "full") for name, places in sound_room.LAYOUTS.items())
    glows = "\n".join(image(SPEAKER_GLOW + i, "jellyelec-sound-glow.png") for i in range(1, SPEAKERS + 1))
    dots = "\n".join(image(SPEAKER_DOT + i, "jellyelec-sound-speaker.png") for i in range(1, SPEAKERS + 1))
    names = "\n".join(f'''        <control type="label" id="{SPEAKER_NAME + i}">
            <left>{OFF_SCREEN}</left>
            <top>{OFF_SCREEN}</top>
            <width>80</width>
            <height>26</height>
            <align>center</align>
            <font>JE_Small</font>
            <textcolor>99C8D2E6</textcolor>
        </control>''' for i in range(1, SPEAKERS + 1))
    shadows = "\n".join(image(OBJECT_SHADOW + i, "jellyelec-sound-shadow.png") for i in range(1, OBJECTS + 1))
    objects = "\n".join(image(OBJECT_DOT + i, "jellyelec-sound-object.png") for i in range(1, OBJECTS + 1))
    return f'''        <!-- The Sound view (sound_view.py, from tools/sound_xml.py): a room seen from behind the
             seat, its speakers lit by how loud they are and its Atmos or DTS:X objects where the
             mix puts them, read by Soundstage on the server. Shown while
             script.jellyelec.sound_mode is set (corner or full), except under the OSD. -->
        <control type="group">
            <visible>{SOUND_ON} + !Window.IsVisible(videoosd)</visible>
            <animation effect="fade" time="200">Visible</animation>
            <animation effect="fade" time="200">Hidden</animation>
{groups}
        <!-- Speakers: glow, then the speaker, then its name (sound_view.py) -->
{glows}
{dots}
{names}
        <!-- Objects: a shadow on the floor under each, then the object (sound_view.py) -->
{shadows}
{objects}
        </control>
'''
