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
# Object sizes, and how big each of the view's sizes draws them. sound_view.py has the same.
OBJECT_SIZE = 84
SHADOW_SIZE = (34, 11)
SIZES = {"full": 1.0, "corner": 0.62}


# The speakers start off screen and are placed by sound_view.py when the view opens or changes
# size; it shows and hides speakers and names too, so they have no <visible> of their own (a
# skin condition would override the add-on's setVisible).
OFF_SCREEN = -200

# Everything that changes while the view is on, as one property, set once a frame. Kodi only
# lets an add-on change one thing on screen in each gap between its frames, so the skin lights
# and moves everything from this one change. Marks end in "." ("|" can't: in a skin condition
# it means "or"), and sound_view.py writes the same:
#   "s3g5."   speaker 3 glows at step 5 of GLOW_STEPS (a speaker not in it is quiet)
#   "o3v."    object 3 is sounding; "o3x4." and "o3y4." add bit 4 of its place on screen
#   "h3v."    object 3's shadow shows; "h3x4.", "h3y4." its place
# A place is in steps of PLACE_STEP pixels from the screen's top left, one slide per bit, so
# PLACE_BITS slides take it anywhere; each slide glides over SLIDE_MS, so between frames the
# objects move smoothly at Kodi's own rate.
FRAME = P.format("frame")
GLOW = FRAME
PLACE_STEP = 2
PLACE_BITS = 10
SLIDE_MS = 60
GLOW_STEPS = 8
GLOW_MOST = 90  # percent, at the loudest
BRIGHT_FROM = 5  # the speaker itself brightens from this step


def glow_image(i):
    """Speaker i's glow: shown while it sounds, at its step's strength."""
    fades = "".join(
        f'\n            <animation effect="fade" start="100" end="{round(GLOW_MOST * step / GLOW_STEPS)}" time="0" '
        f'condition="String.Contains({GLOW},s{i}g{step}.)">Conditional</animation>'
        for step in range(1, GLOW_STEPS + 1)
    )
    return image(SPEAKER_GLOW + i, "jellyelec-sound-glow.png",
                 f"\n            <visible>String.Contains({GLOW},s{i}g)</visible>{fades}")


def speaker_image(i):
    """Speaker i itself: dim, and bright while it's loud."""
    loud = " | ".join(f"String.Contains({GLOW},s{i}g{step}.)" for step in range(BRIGHT_FROM, GLOW_STEPS + 1))
    return image(SPEAKER_DOT + i, "jellyelec-sound-speaker.png",
                 f'\n            <colordiffuse>F0E6F0FF</colordiffuse>'
                 f'\n            <animation effect="fade" start="100" end="37" time="0" '
                 f'condition="![{loud}]">Conditional</animation>')


def mover(mark, i, inside):
    """A group at the screen's top left that the frame property slides to object i's place."""
    slides = "".join(
        f'\n            <animation effect="slide" start="0,0" end="{PLACE_STEP << bit},0" time="{SLIDE_MS}" '
        f'condition="String.Contains({FRAME},{mark}{i}x{bit}.)">Conditional</animation>'
        f'\n            <animation effect="slide" start="0,0" end="0,{PLACE_STEP << bit}" time="{SLIDE_MS}" '
        f'condition="String.Contains({FRAME},{mark}{i}y{bit}.)">Conditional</animation>'
        for bit in range(PLACE_BITS)
    )
    return f'''        <control type="group">
            <visible>String.Contains({FRAME},{mark}{i}v.)</visible>{slides}
{inside}
        </control>'''


def centred(texture, width, height, mode):
    """An image centred on its group's place, for one of the view's sizes."""
    return f'''            <control type="image">
                <left>{-round(width / 2)}</left>
                <top>{-round(height / 2)}</top>
                <width>{round(width)}</width>
                <height>{round(height)}</height>
                <texture>{texture}</texture>
                <visible>String.IsEqual({P.format("mode")},{mode})</visible>
            </control>'''


def object_group(i):
    return mover("o", i, "\n".join(
        centred("jellyelec-sound-object.png", OBJECT_SIZE * scale, OBJECT_SIZE * scale, mode)
        for mode, scale in SIZES.items()))


def shadow_group(i):
    return mover("h", i, "\n".join(
        centred("jellyelec-sound-shadow.png", SHADOW_SIZE[0] * scale, SHADOW_SIZE[1] * scale, mode)
        for mode, scale in SIZES.items()))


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
    glows = "\n".join(glow_image(i) for i in range(1, SPEAKERS + 1))
    dots = "\n".join(speaker_image(i) for i in range(1, SPEAKERS + 1))
    names = "\n".join(f'''        <control type="label" id="{SPEAKER_NAME + i}">
            <left>{OFF_SCREEN}</left>
            <top>{OFF_SCREEN}</top>
            <width>80</width>
            <height>26</height>
            <align>center</align>
            <font>JE_Small</font>
            <textcolor>99C8D2E6</textcolor>
        </control>''' for i in range(1, SPEAKERS + 1))
    shadows = "\n".join(shadow_group(i) for i in range(1, OBJECTS + 1))
    objects = "\n".join(object_group(i) for i in range(1, OBJECTS + 1))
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
        <!-- Objects: a shadow on the floor under each, then the object, moved by the frame
             property (sound_view.py) -->
{shadows}
{objects}
        </control>
'''
