"""The media badge card shown when a movie or episode starts: its clear logo, then badges for
what's playing (resolution, Dolby Vision or HDR, the audio track and its language), and how
long it runs and when it ends. Dolby Vision and HDR badges are purple, Atmos and DTS:X blue.

It's drawn by a skin dialog of its own (Custom_1109_TopBarOverlay.xml, from
resources/skin_patch/), which reads it from properties on Kodi's home window and opens and
closes by itself; with nothing to focus, it never takes the remote's keys.

Starting playback, the TV, receiver and video processor often go blank for a few seconds
while they switch refresh rate and HDR mode. So the card waits until the video is really
playing (not paused or buffering, and moving on) and then a few seconds more (the delay
setting), shows for as long as the time on screen setting says, and fades out.

Settings › Picture and Sound › Media badges when playback starts chooses JellyELEC's card,
signde PPI's codec logos (when that add-on is installed: then JellyELEC shows nothing, and
signde PPI's own service shows its logos), or neither.
"""

import time
from datetime import datetime, timedelta

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import picker
from resources.lib.formatting import clock_text, media_parts, runtime_text
from resources.lib.jsonrpc import JsonRpcError, call
from resources.lib.key_requests import HOME_WINDOW_ID
from resources.lib.kodi import ADDON_ID, log

PREFIX = f"{ADDON_ID}.startcard_"
STYLE_SETTING = "playback_badges"
JELLYELEC = "JellyELEC"
SIGNDE_PPI = "signde PPI"
OFF = "Off"
STYLES = (JELLYELEC, SIGNDE_PPI, OFF)
SIGNDE_PPI_ADDON = "script.signde.tinyppi"

# Seconds after the video starts moving before the card shows, and how long it stays.
DELAY_SETTING = "playback_badges_delay"
DELAY_CHOICES = ("3", "5", "8", "10", "15")
DEFAULT_DELAY = "8"
DURATION_SETTING = "playback_badges_duration"
DURATION_CHOICES = ("5", "10", "15", "20", "30")
DEFAULT_DURATION = "10"
MAX_BADGES = 5
# The card's background comes in these widths (VideoFullScreen.xml); the narrowest that fits
# the badges is used.
CARD_WIDTHS = (560, 640, 720, 800, 880, 960, 1040, 1200)
# Roughly how wide a badge's text is, in JE_Kicker, per character (a little over, to be safe);
# each badge's padding and the gap after it; and the card's margins either side of the row.
BADGE_CHARACTER_WIDTH = 9.5
BADGE_EXTRA_WIDTH = 36
CARD_PADDING = 76

# Badge kinds, which the skin colours.
DOLBY_VISION = "dv"
HDR = "hdr"
IMMERSIVE_AUDIO = "immersive"
PLAIN = ""

NAMES = (["show", "width", "meta"] + [f"badge_{number}" for number in range(1, MAX_BADGES + 1)]
         + [f"kind_{number}" for number in range(1, MAX_BADGES + 1)])


# The setting -------------------------------------------------------------------------------

def signde_ppi_installed():
    return xbmc.getCondVisibility(f"System.HasAddon({SIGNDE_PPI_ADDON}) + "
                                  f"System.AddonIsEnabled({SIGNDE_PPI_ADDON})")


def style():
    """JellyELEC, signde PPI or Off. signde PPI counts as Off once it's no longer installed."""
    value = xbmcaddon.Addon().getSetting(STYLE_SETTING)
    if value not in STYLES:
        return JELLYELEC
    if value == SIGNDE_PPI and not signde_ppi_installed():
        return OFF
    return value


def choices():
    """(value, label, second line) for the setting's picker: signde PPI only when installed."""
    options = [(JELLYELEC, "JellyELEC", f"A card with the logo and badges, for {duration_seconds()} seconds")]
    if signde_ppi_installed():
        options.append((SIGNDE_PPI, "signde PPI", "Its codec logos (turn on in its settings)"))
    options.append((OFF, "Off", ""))
    return options


def delay_seconds():
    value = xbmcaddon.Addon().getSetting(DELAY_SETTING)
    return int(value if value in DELAY_CHOICES else DEFAULT_DELAY)


def duration_seconds():
    value = xbmcaddon.Addon().getSetting(DURATION_SETTING)
    return int(value if value in DURATION_CHOICES else DEFAULT_DURATION)


def change_delay():
    """Pick how long after the picture starts the card waits, from the Settings screen."""
    _pick_seconds("Badge card delay", DELAY_SETTING, DELAY_CHOICES, str(delay_seconds()))


def change_duration():
    """Pick how long the card stays on screen, from the Settings screen."""
    _pick_seconds("Badge card time on screen", DURATION_SETTING, DURATION_CHOICES, str(duration_seconds()))


def _pick_seconds(title, setting_id, values, current):
    choice = picker.choose(title, [(f"{value} seconds", "") for value in values], values.index(current))
    if choice is not None:
        xbmcaddon.Addon().setSetting(setting_id, values[choice])


def change():
    """Pick JellyELEC, signde PPI or Off, from the Settings screen."""
    options = choices()
    values = [value for value, _label, _line in options]
    current = values.index(style()) if style() in values else -1
    choice = picker.choose("Media badges when playback starts",
                           [(label, line) for _value, label, line in options], current)
    if choice is not None:
        xbmcaddon.Addon().setSetting(STYLE_SETTING, values[choice])


def description():
    """The Settings row's description, with a reminder when both would show their badges."""
    text = ("When a movie or episode starts or resumes, a card shows its logo and badges for "
            "the picture and sound (Dolby Vision, HDR, Atmos and so on), and when it ends.")
    if not signde_ppi_installed():
        return text
    if style() == JELLYELEC:
        return text + (" signde PPI is installed too: turn off its own \"On playback start\" logos, "
                       "or choose it here instead.")
    if style() == SIGNDE_PPI:
        return ("signde PPI shows its codec logos when playback starts (turn on \"On playback start\" "
                "in its settings). JellyELEC's card stays hidden.")
    return text


# The card ----------------------------------------------------------------------------------

class StartCard:
    """The card for one playback. Call update() as it plays and close() when it ends."""

    def __init__(self, data, source):
        self._data = data
        self._source = source
        self._enabled = style() == JELLYELEC and data.get("Type") in ("Movie", "Episode")
        self._playing_since = None
        self._last_position = None
        self._shown_at = None
        self._checked = False
        self._done = not self._enabled
        self._delay = delay_seconds()
        self._duration = duration_seconds()

    def update(self, position, paused):
        if self._done:
            return
        now = time.monotonic()
        if self._shown_at is not None:
            if not self._checked and now - self._shown_at >= 1:
                self._checked = True
                _log_visibility()
            if now - self._shown_at >= self._duration:
                self.close()
            return

        moving = self._last_position is not None and position > self._last_position
        self._last_position = position
        if paused or xbmc.getCondVisibility("Player.Caching"):
            self._playing_since = None
        elif self._playing_since is None:
            if moving:
                self._playing_since = now
        elif now - self._playing_since >= self._delay:
            self._show(position)

    def close(self):
        """Hide the card (it fades out) and don't show it again for this playback."""
        self._done = True
        if self._shown_at is not None:
            xbmcgui.Window(HOME_WINDOW_ID).clearProperty(PREFIX + "show")

    def _show(self, position):
        badges = self._badges()
        home = xbmcgui.Window(HOME_WINDOW_ID)
        for name in NAMES:
            home.clearProperty(PREFIX + name)
        for number, (text, kind) in enumerate(badges[:MAX_BADGES], start=1):
            home.setProperty(f"{PREFIX}badge_{number}", text)
            home.setProperty(f"{PREFIX}kind_{number}", kind)
        home.setProperty(PREFIX + "width", str(_card_width(badges)))
        home.setProperty(PREFIX + "meta", self._meta(position))
        home.setProperty(PREFIX + "show", "true")
        self._shown_at = time.monotonic()
        log(f"Start card: {', '.join(text for text, _kind in badges)}.")

    def _badges(self):
        """(text, kind) for each badge, as for "Dolby Vision · Profile 8.1"."""
        streams = (self._source or {}).get("MediaStreams") or []
        video = next((stream for stream in streams if stream.get("Type") == "Video"), None)
        resolution, dynamic_range, _audio_name, _layout = media_parts(self._data, self._source)
        badges = []
        if resolution:
            badges.append((resolution, PLAIN))
        if dynamic_range == "Dolby Vision":
            badges.append((_dolby_vision_text(video), DOLBY_VISION))
        elif dynamic_range:
            badges.append((dynamic_range, HDR))
        else:
            badges.append(("SDR", PLAIN))

        audio = _playing_audio(streams)
        if audio is not None:
            audio_name, layout = media_parts({}, {"MediaStreams": [audio]})[2:]
            text = f"{audio_name} {layout}".strip()
            immersive = "Atmos" in audio_name or "DTS:X" in audio_name
            badges.append((text, IMMERSIVE_AUDIO if immersive else PLAIN))
            language = audio.get("DisplayLanguage") or ""
            if language:
                badges.append((language, PLAIN))
        return [(text, kind) for text, kind in badges if text]

    def _meta(self, position):
        """2h 12m  ·  Ends at 1:28 PM"""
        ticks = self._data.get("RunTimeTicks") or (self._source or {}).get("RunTimeTicks") or 0
        parts = [runtime_text(ticks)] if ticks else []
        try:
            remaining = xbmc.Player().getTotalTime() - position
        except RuntimeError:
            remaining = 0
        if remaining > 0:
            parts.append("Ends at " + clock_text(datetime.now().astimezone() + timedelta(seconds=remaining)))
        return "  ·  ".join(parts)


# What decides whether the skin shows the card (Custom_1109_TopBarOverlay.xml), and whether its
# dialog opened, logged once it's up, so a log shows why if it doesn't.
VISIBILITY_CHECKS = (
    "Window.IsActive(fullscreenvideo)",
    f"!String.IsEmpty(Window(Home).Property({PREFIX}show))",
    "Window.IsVisible(videoosd)",
    "Window.IsVisible(playerprocessinfo)",
    "Window.IsVisible(1109)",
)


def _log_visibility():
    states = ", ".join(f"{condition} {'yes' if xbmc.getCondVisibility(condition) else 'no'}"
                       for condition in VISIBILITY_CHECKS)
    log(f"Start card: {states}.")


def _dolby_vision_text(video):
    """Dolby Vision · Profile 8.1, or plain Dolby Vision when the profile isn't known."""
    profile = (video or {}).get("DvProfile")
    if not profile:
        return "Dolby Vision"
    compatibility = video.get("DvBlSignalCompatibilityId")
    return f"Dolby Vision · Profile {profile}" + (f".{compatibility}" if compatibility else "")


def _playing_audio(streams):
    """The Jellyfin audio stream Kodi is playing: the nth of the file's own audio tracks, as Kodi
    and Jellyfin list them in the same order. Jellyfin's default if that can't be told."""
    audio = [stream for stream in streams if stream.get("Type") == "Audio" and not stream.get("IsExternal")]
    if not audio:
        return None
    try:
        players = call("Player.GetActivePlayers") or []
        player_id = next(player["playerid"] for player in players if player.get("type") == "video")
        properties = call("Player.GetProperties", playerid=player_id,
                          properties=["audiostreams", "currentaudiostream"])
        indexes = [stream["index"] for stream in properties.get("audiostreams") or []]
        position = indexes.index((properties.get("currentaudiostream") or {}).get("index"))
        if len(indexes) == len(audio):
            return audio[position]
    except (JsonRpcError, StopIteration, ValueError, KeyError):
        pass
    return next((stream for stream in audio if stream.get("IsDefault")), audio[0])


def _card_width(badges):
    """The narrowest card that fits the badges in one row."""
    needed = CARD_PADDING + sum(len(text) * BADGE_CHARACTER_WIDTH + BADGE_EXTRA_WIDTH
                                for text, _kind in badges[:MAX_BADGES])
    return next((width for width in CARD_WIDTHS if width >= needed), CARD_WIDTHS[-1])
