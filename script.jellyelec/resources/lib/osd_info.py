"""What the player's OSD and seek bar show about the title, and the requests its buttons send.

The OSD and seek bar are skin windows (VideoOSD.xml and DialogSeekBar.xml, from
resources/skin_patch/), so they read the title's logo, name and badges from properties on
Kodi's home window, which JellyELEC sets when playback starts and clears when it ends.

The OSD's Chapters, Audio, Subtitles and Return to live buttons can't run JellyELEC's code
themselves; they set the request property (key_requests.py) and close the OSD, and the
running player picks the request up within a quarter of a second.

For Live TV the seek bar shows the programme rather than the stream: its own progress bar
(made of segments the skin shows one by one, since a skin progress bar can only follow Kodi's
own numbers), the time left, Ends at, and how far behind live a rewind has left you.
"""

from contextlib import contextmanager

import xbmcgui

from resources.lib.formatting import (
    age_rating,
    clock_text,
    elapsed_and_length,
    episode_heading,
    format_time,
    media_badges,
    minutes_text,
    parse_date,
    spotlight_meta,
    time_range_text,
)
from resources.lib.key_requests import HOME_WINDOW_ID
from resources.lib.kodi import ADDON_ID
from resources.lib.listitems import logo_url

PREFIX = f"{ADDON_ID}.osd_"
MAX_BADGES = 4
# Segments of the Live TV programme's progress bar, in DialogSeekBar.xml.
LIVE_SEGMENTS = 40
# Behind live by less than this counts as live (the buffer is always a little behind).
BEHIND_LIVE_SECONDS = 10
NAMES = (
    ["logo", "title", "subtitle", "panel", "live", "live_left", "live_right", "behind", "about", "plot",
     "return"]
    + [f"badge_{number}" for number in range(1, MAX_BADGES + 1)]
    + [f"segment_{number}" for number in range(1, LIVE_SEGMENTS + 1)]
)


def show(client, data, source):
    """Fill in the OSD for a movie, episode, trailer or extra."""
    is_episode = data.get("Type") == "Episode"
    if is_episode:
        title, subtitle = data.get("SeriesName", ""), episode_heading(data)
    else:
        parts = [str(data.get("ProductionYear") or ""), age_rating(data.get("OfficialRating") or "")]
        title, subtitle = data.get("Name", ""), "  ·  ".join(part for part in parts if part)
    badges = media_badges(data, source)

    values = {"logo": logo_url(client, data) or "", "title": title, "subtitle": subtitle,
              # Down from the Jellyfin web style OSD's buttons: about the title, and its plot.
              "about": _about(data), "plot": data.get("Overview") or ""}
    for number in range(1, MAX_BADGES + 1):
        values[f"badge_{number}"] = badges[number - 1] if number <= len(badges) else ""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    for name, value in values.items():
        home.setProperty(PREFIX + name, value)


def _about(data):
    """Year · rating · runtime · genres, for the OSD's About panel."""
    genres = " / ".join((data.get("Genres") or [])[:3])
    return "  ·  ".join(part for part in (spotlight_meta(data), genres) if part)


def take_return_button():
    """The OSD button that opened a panel (Chapters, Audio, Subtitles), so the OSD can come
    back on it when the panel closes; "" if the panel was opened with a key."""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    button = home.getProperty(PREFIX + "return")
    home.clearProperty(PREFIX + "return")
    return button


def show_live(channel, logo, now):
    """Fill in the OSD for a Live TV channel: its logo, the programme on now, and that
    programme's progress. Call again every so often to move the progress along."""
    program = channel.get("CurrentProgram") or {}
    start, end = parse_date(program.get("StartDate")), parse_date(program.get("EndDate"))
    times = time_range_text(start, end)
    values = {
        "live": "true",
        "logo": logo or "",
        "title": program.get("Name") or channel.get("Name", ""),
        "subtitle": "  ·  ".join(part for part in (channel.get("Name", ""), times) if part),
    }

    elapsed, length = elapsed_and_length(start, end, now)
    filled = round(LIVE_SEGMENTS * elapsed / length) if length else 0
    for number in range(1, LIVE_SEGMENTS + 1):
        values[f"segment_{number}"] = "true" if number <= filled else ""
    if length:
        values["live_left"] = f"{minutes_text(elapsed)} in"
        values["live_right"] = f"{minutes_text(length - elapsed)} left  ·  Ends at {clock_text(end)}"
    else:
        values["live_left"] = values["live_right"] = ""

    home = xbmcgui.Window(HOME_WINDOW_ID)
    for name, value in values.items():
        home.setProperty(PREFIX + name, value)


def show_behind_live(seconds):
    """'0:30 behind live' after a rewind; nothing when watching live."""
    text = f"{format_time(seconds)} behind live" if seconds >= BEHIND_LIVE_SECONDS else ""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    if home.getProperty(PREFIX + "behind") != text:
        home.setProperty(PREFIX + "behind", text)


def set_skip_intro(shown):
    """The OSD's Skip intro button: shown while an episode's intro plays."""
    window = xbmcgui.Window(HOME_WINDOW_ID)
    if shown:
        window.setProperty(PREFIX + "skip_intro", "true")
    else:
        window.clearProperty(PREFIX + "skip_intro")


def set_sound_enabled(enabled):
    """The OSD's Sound button: shown while something plays with the Sound view on."""
    window = xbmcgui.Window(HOME_WINDOW_ID)
    if enabled:
        window.setProperty(f"{ADDON_ID}.sound_enabled", "true")
    else:
        window.clearProperty(f"{ADDON_ID}.sound_enabled")


def clear():
    home = xbmcgui.Window(HOME_WINDOW_ID)
    for name in NAMES:
        home.clearProperty(PREFIX + name)


@contextmanager
def panel_open():
    """While one of JellyELEC's panels (chapters, audio, subtitles) is over the video, the seek
    bar stays out of the way."""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    home.setProperty(PREFIX + "panel", "true")
    try:
        yield
    finally:
        home.clearProperty(PREFIX + "panel")
