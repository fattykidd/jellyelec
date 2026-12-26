"""Settings › Picture and Sound › Player controls: the OSD and seek bar in JellyELEC's style or
Jellyfin web's, and what the Jellyfin web style shows that the skin can't work out itself.

Match the look (the default) gives HT Black the Jellyfin web style and Classic JellyELEC's.
Both styles are in the skin's OSD and seek bar (VideoOSD.xml and DialogSeekBar.xml, from
tools/osd_xml.py); a property on Kodi's home window says which shows. Live TV always has the
JellyELEC style.

The Jellyfin web style's seek bar marks where the credits start, and while seeking (or while
it has focus on the OSD, where Left and Right jump a chapter) shows the chapter it will land in,
with its picture from Jellyfin, near that spot on the bar. The skin
can't place a card by a number, so it has PREVIEW_SLOTS cards along the bar and shows the one
whose number is in a property.
"""

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import chapters
from resources.lib.api import TICKS_PER_SECOND
from resources.lib.formatting import format_time
from resources.lib.key_requests import HOME_WINDOW_ID
from resources.lib.kodi import HT_BLACK, look

SETTING = "player_controls"
MATCH_LOOK = "Match the look"
JELLYELEC = "JellyELEC"
JELLYFIN_WEB = "Jellyfin web"
CHOICES = (MATCH_LOOK, JELLYELEC, JELLYFIN_WEB)

# Properties on the home window, as osd_info.py's (script.jellyelec.osd_...).
PREFIX = "script.jellyelec.osd_"
WEB = "web"
CREDITS = "credits"
PREVIEW_FILL = (640, 360)     # the preview card is 16:9 (420x236 on screen)
PREVIEW = ("preview_slot", "preview_image", "preview_name", "preview_time")
NAMES = (WEB, CREDITS) + PREVIEW

# When the chapter preview shows: while seeking, just after a seek or a chapter jump, and while
# the seek bar has focus on the OSD (its unseen button, 250 in VideoOSD.xml).
PREVIEW_WANTED = ("Player.Seeking | Player.DisplayAfterSeek"
                  " | [Window.IsVisible(videoosd) + Control.HasFocus(250)]")

# Places along the bar the chapter preview can show at (DialogSeekBar.xml has a card for each).
PREVIEW_SLOTS = 11


def setting():
    value = xbmcaddon.Addon().getSetting(SETTING)
    return value if value in CHOICES else MATCH_LOOK


def labels():
    return [(MATCH_LOOK, "Jellyfin web's for HT Black, JellyELEC's for Classic"),
            (JELLYELEC, "A row of ringed buttons, each named as you move along it"),
            (JELLYFIN_WEB, "Thin bar with chapter marks and previews; buttons as on Jellyfin's web app")]


def web_style():
    choice = setting()
    if choice == MATCH_LOOK:
        return look() == HT_BLACK
    return choice == JELLYFIN_WEB


class SeekBarExtras:
    """For one playback: the Jellyfin web style's credits mark and chapter preview. Call
    update() every check while it plays, and close() when it ends."""

    def __init__(self, client, data):
        self._client = client
        self._data = data
        self._home = xbmcgui.Window(HOME_WINDOW_ID)
        self._web = web_style()
        self._chapters = None  # (start seconds, name, picture URL), once fetched
        self._credits_shown = None
        self._slot = None
        self._set(WEB, "true" if self._web else "")

    def update(self, total, credits):
        """total: the length in seconds; credits: (start, end) seconds, or None if not known."""
        if not self._web:
            return
        self._show_credits(total, credits)
        if xbmc.getCondVisibility(PREVIEW_WANTED):
            self._show_preview(total)
        elif self._slot is not None:
            self._slot = None
            for name in PREVIEW:
                self._set(name, "")

    def close(self):
        for name in NAMES:
            self._home.clearProperty(PREFIX + name)

    def _show_credits(self, total, credits):
        """The credits, from where they start to the end, as Kodi's ranges control reads them:
        percentages, "start,end"."""
        if not total or not credits or credits == self._credits_shown:
            return
        self._credits_shown = credits
        start = max(0.0, min(100.0, 100 * credits[0] / total))
        self._set(CREDITS, f"{start:.2f},100")

    def _show_preview(self, total):
        """The chapter where the seek will land (or has just landed)."""
        if not total:
            return
        if self._chapters is None:
            self._chapters = self._fetch_chapters()
        if not self._chapters:
            return
        seconds = _seconds(xbmc.getInfoLabel("Player.SeekTime")) if xbmc.getCondVisibility("Player.Seeking") else None
        if seconds is None:
            seconds = _seconds(xbmc.getInfoLabel("Player.Time")) or 0
        index = 0
        for number, (start, _name, _picture) in enumerate(self._chapters):
            if start <= seconds:
                index = number
        _start, name, picture = self._chapters[index]
        slot = round((PREVIEW_SLOTS - 1) * min(max(seconds / total, 0), 1))
        self._slot = slot
        self._set("preview_image", picture)
        self._set("preview_name", name)
        self._set("preview_time", format_time(seconds))
        self._set("preview_slot", str(slot))

    def _fetch_chapters(self):
        found = []
        for index, chapter in enumerate(chapters.jellyfin_chapters(self._client, self._data)):
            tag = chapter.get("ImageTag")
            # Cropped to the card's 16:9, so its rounded corners fall on the picture's corners.
            picture = (self._client.image_url(self._data["Id"], f"Chapter/{index}", tag,
                                              fill=PREVIEW_FILL) if tag else "")
            found.append(((chapter.get("StartPositionTicks") or 0) / TICKS_PER_SECOND,
                          chapter.get("Name") or f"Chapter {index + 1}", picture))
        return found

    def _set(self, name, value):
        if self._home.getProperty(PREFIX + name) != value:
            self._home.setProperty(PREFIX + name, value)


def _seconds(text):
    """Seconds from Kodi's "1:25:47" or "25:47"; None if it isn't a time."""
    try:
        parts = [int(part) for part in text.strip().split(":")]
    except ValueError:
        return None
    if not parts:
        return None
    seconds = 0
    for part in parts:
        seconds = seconds * 60 + part
    return seconds
