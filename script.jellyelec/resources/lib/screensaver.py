"""JellyELEC's screensaver: films from your library while the box sits idle, and the paused
film's own picture while a film is paused.

Idle, it's one of two looks (Settings › Screensaver):
  Now Showing  a cinema lobby: one film at a time, its poster, title, details and plot.
  Fanart       the film's backdrop, full screen and drifting slowly, with its logo.
Films come from the whole library at random and change every so often, cross-fading.

While a film is paused, after a while the screen shows the film's backdrop, how far in it is,
how long is left and when it would end; a while longer and it fades almost to black, leaving
a dim clock that moves a little every minute.

Any key wakes it, and does nothing else. It closes by itself if something starts playing, or
the paused film carries on (from a phone, say).

The background service watches for the box sitting idle (Watcher.check, every couple of
seconds), and opens the screensaver. While it's on, Kodi's own screensaver is held off, so
the two don't take turns; with Screensaver set to Off, Kodi's own works as it always has.
"""

import threading
import time
from datetime import datetime, timedelta

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.api import JellyfinError
from resources.lib.formatting import clock_text, format_time, media_badges, minutes_text, runtime_text
from resources.lib.kodi import log, screen
from resources.lib.listitems import logo_url

# Add-on settings, the choices each offers, and the defaults (as in settings.xml).
STYLE_SETTING = "screensaver_style"
NOW_SHOWING, FANART, OFF = "Now Showing", "Fanart", "Off"
STYLES = (NOW_SHOWING, FANART, OFF)
START_SETTING = "screensaver_minutes"
START_CHOICES = ("2", "3", "5", "10", "15", "30")
CHANGE_SETTING = "screensaver_seconds"
CHANGE_CHOICES = ("10", "15", "20", "30", "60")
PAUSED_SETTING = "screensaver_paused"
PAUSED_CHOICES = ("Off", "1", "2", "5", "10")
DIM_SETTING = "screensaver_dim"
DIM_CHOICES = ("Off", "5", "10", "15", "30")
DEFAULTS = {STYLE_SETTING: NOW_SHOWING, START_SETTING: "5", CHANGE_SETTING: "20",
            PAUSED_SETTING: "2", DIM_SETTING: "10"}

# Control and window IDs.
HOME_WINDOW_ID = 10000
RUNNING_PROPERTY = "script.jellyelec.running"  # set by JellyELEC while it's open (appliance.py)
SHOWING_PROPERTY = "script.jellyelec.screensaver"  # set while the screensaver is up, from either side

# How many films to fetch at a time, and how long a new picture gets to load before it's shown.
BATCH = 12
LOAD_SECONDS = 1.5
TICK_SECONDS = 0.25
# The dim clock moves to the next of DIM_SPOTS (in the skin) this often.
DIM_MOVE_SECONDS = 60
DIM_SPOTS = 6

# Titles longer than this take two lines in Now Showing (about what fits at its size), and
# longer than twice that, a smaller font.
TITLE_LINE_CHARACTERS = 16

POSTER_HEIGHT = 840
BACKDROP_WIDTH = 1920


# Settings ------------------------------------------------------------------------------

def setting(setting_id):
    value = xbmcaddon.Addon().getSetting(setting_id)
    choices = {STYLE_SETTING: STYLES, START_SETTING: START_CHOICES, CHANGE_SETTING: CHANGE_CHOICES,
               PAUSED_SETTING: PAUSED_CHOICES, DIM_SETTING: DIM_CHOICES}[setting_id]
    return value if value in choices else DEFAULTS[setting_id]


def _minutes(setting_id):
    """A setting in minutes, as seconds; None when it's Off."""
    value = setting(setting_id)
    return None if value == OFF else int(value) * 60


def style_summary():
    return setting(STYLE_SETTING)


def start_summary():
    return f"After {setting(START_SETTING)} minutes"


def change_summary():
    return f"Every {setting(CHANGE_SETTING)} seconds"


def paused_summary():
    value = setting(PAUSED_SETTING)
    return "Off" if value == OFF else f"After {value} minute{'' if value == '1' else 's'}"


def dim_summary():
    value = setting(DIM_SETTING)
    return "Off" if value == OFF else f"{value} minutes later"


def style_labels():
    return [(NOW_SHOWING, "One film at a time, poster and all, like a cinema lobby"),
            (FANART, "The film's backdrop, full screen, with its logo"),
            (OFF, "Kodi's own screensaver, as set in Kodi's settings")]


def start_labels():
    return [(f"After {value} minutes", "") for value in START_CHOICES]


def change_labels():
    return [(f"Every {value} seconds", "") for value in CHANGE_CHOICES]


def paused_labels():
    return [("Off", "") if value == OFF else (f"After {value} minute{'' if value == '1' else 's'}", "")
            for value in PAUSED_CHOICES]


def dim_labels():
    return [("Off: stay as it is", "") if value == OFF else (f"{value} minutes later", "")
            for value in DIM_CHOICES]


# Watching for idle (in the background service) ----------------------------------------------

class Watcher:
    """Opens the screensaver when the box has sat idle long enough. Call check() every couple
    of seconds; it blocks while the screensaver is showing."""

    def __init__(self, make_client):
        self._make_client = make_client  # returns a signed-in client, or None
        self._inhibited = None
        self._quiet_until = 0.0
        self._media_seen = time.monotonic()  # when something was last playing

    def check(self):
        style = setting(STYLE_SETTING)
        self._hold_off_kodis_screensaver(style != OFF)
        if style == OFF or time.monotonic() < self._quiet_until:
            return
        if xbmcgui.Window(HOME_WINDOW_ID).getProperty(SHOWING_PROPERTY):
            return  # already up (Try it now, from Settings)

        idle = xbmc.getGlobalIdleTime()
        if xbmc.getCondVisibility("Player.HasVideo + Player.Paused"):
            after = _minutes(PAUSED_SETTING)
            if after is not None and idle >= after:
                self._show(style, paused=True, threshold=after)
        elif xbmc.getCondVisibility("Player.HasMedia"):
            self._media_seen = time.monotonic()
        else:
            # Watching a film isn't idle, though no key is pressed for hours (and some remotes'
            # keys, such as Stop from the Unfolded Circle integration, don't count as a key
            # press to Kodi): idle starts once nothing plays.
            idle = min(idle, time.monotonic() - self._media_seen)
            after = int(setting(START_SETTING)) * 60
            if idle >= after and xbmcgui.Window(HOME_WINDOW_ID).getProperty(RUNNING_PROPERTY):
                self._show(style, paused=False, threshold=after)

    def _show(self, style, paused, threshold):
        client = None if paused else self._make_client()
        if not paused and client is None:
            return  # not signed in: there's nothing to show
        log("Idle: starting the screensaver" + (" for the paused film." if paused else "."))
        if not show(client, style, paused):
            # It closed by itself (something started playing, or the film carried on): wait
            # a full spell before showing it again, as nobody has touched the remote.
            self._quiet_until = time.monotonic() + threshold

    def _hold_off_kodis_screensaver(self, hold):
        if hold != self._inhibited:
            xbmc.executebuiltin(f"InhibitScreensaver({'true' if hold else 'false'})")
            self._inhibited = hold


def try_now(client):
    """Settings › Screensaver › Try it now: the films, in the chosen look (Now Showing when
    it's Off), until a key is pressed."""
    style = setting(STYLE_SETTING)
    show(client, NOW_SHOWING if style == OFF else style, paused=False)


def show(client, style, paused):
    """Show the screensaver until it's woken or closes by itself. True if a key woke it."""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    home.setProperty(SHOWING_PROPERTY, "true")
    # A paused film's OSD, if it was left open, would show through: it closes first.
    xbmc.executebuiltin("Dialog.Close(videoosd)")
    try:
        window = ScreensaverWindow(*screen("jellyelec-screensaver.xml"))
        window.client = client
        window.style = style
        window.paused = paused
        window.doModal()
        woken = window.woken
        del window
    finally:
        home.clearProperty(SHOWING_PROPERTY)
    return woken


# The screen ---------------------------------------------------------------------------------

class ScreensaverWindow(xbmcgui.WindowXMLDialog):
    """Set client (None while paused), style and paused before calling doModal()."""

    client = None
    style = NOW_SHOWING
    paused = False

    def onInit(self):
        self.woken = False
        self._stop = threading.Event()
        self.setProperty("style", "fanart" if self.style == FANART else "nowshowing")
        self.setProperty("mode", "paused" if self.paused else "films")
        target = self._run_paused if self.paused else self._run_films
        threading.Thread(target=target, daemon=True).start()

    def onAction(self, action):
        # Any key wakes it, and does nothing else.
        self.woken = True
        self._close()

    def _close(self):
        self._stop.set()
        self.close()

    # Films ------------------------------------------------------------------------------

    def _run_films(self):
        films = []
        front = None
        change_seconds = int(setting(CHANGE_SETTING))
        while not self._stop.is_set():
            if not films:
                films = self._fetch_films()
                if not films and front is None:
                    self._close()  # nothing to show
                    return
            if films:
                back = "b" if front == "a" else "a"
                self._fill(back, films.pop())
                if self._wait(LOAD_SECONDS if front else 0.3):
                    return
                front = back
                self.setProperty("front", front)
            if self._wait(change_seconds):
                return

    def _fetch_films(self):
        try:
            films = self.client.get_random_movies(BATCH)
        except JellyfinError as error:
            log(f"Screensaver couldn't fetch films: {error}", xbmc.LOGWARNING)
            return []
        if self.style == FANART:
            return [film for film in films if film.get("BackdropImageTags")]
        return [film for film in films if (film.get("ImageTags") or {}).get("Primary")]

    def _fill(self, slot, film):
        """Set one of the two layers (a or b) to a film, ready to cross-fade to."""
        client = self.client
        poster_tag = (film.get("ImageTags") or {}).get("Primary")
        backdrops = film.get("BackdropImageTags") or []
        title = film.get("Name", "")
        meta = []
        if film.get("ProductionYear"):
            meta.append(str(film["ProductionYear"]))
        if film.get("RunTimeTicks"):
            meta.append(runtime_text(film["RunTimeTicks"]))
        if film.get("OfficialRating"):
            meta.append(film["OfficialRating"])
        if film.get("Genres"):
            meta.append(", ".join(film["Genres"][:2]))
        directors = [person["Name"] for person in film.get("People") or () if person.get("Type") == "Director"]
        badges = media_badges(film)[:3]

        values = {
            "title": title,
            "title_lines": "1" if len(title) <= TITLE_LINE_CHARACTERS else
                           "2" if len(title) <= 2 * TITLE_LINE_CHARACTERS else "small",
            "meta": "  ·  ".join(meta),
            "plot": film.get("Overview") or "",
            "directed": f"Directed by {', '.join(directors[:2])}" if directors else "",
            "poster": client.image_url(film["Id"], "Primary", poster_tag, max_height=POSTER_HEIGHT) if poster_tag else "",
            "fanart": client.image_url(film["Id"], "Backdrop", backdrops[0], max_width=BACKDROP_WIDTH) if backdrops else "",
            "logo": logo_url(client, film) or "",
        }
        for number in range(1, 4):
            values[f"badge{number}"] = badges[number - 1] if number <= len(badges) else ""
        for name, value in values.items():
            self.setProperty(f"{slot}_{name}", value)

    def _wait(self, seconds):
        """Wait, closing if something starts playing. True if it's time to stop."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self._stop.wait(TICK_SECONDS):
                return True
            if xbmc.getCondVisibility("Player.HasMedia"):
                self._close()
                return True
        return False

    # The paused film --------------------------------------------------------------------------

    def _run_paused(self):
        player = xbmc.Player()
        dim_after = _minutes(DIM_SETTING)
        started = time.monotonic()
        spot = 0
        moved_at = None
        updated_at = 0.0
        while not self._stop.wait(TICK_SECONDS):
            if not xbmc.getCondVisibility("Player.HasVideo + Player.Paused"):
                self._close()  # it carried on, or stopped, without us
                return
            now = time.monotonic()
            if now - updated_at >= 15:
                self._show_position(player)
                updated_at = now
            if dim_after is not None and now - started >= dim_after:
                if moved_at is None or now - moved_at >= DIM_MOVE_SECONDS:
                    spot = spot % DIM_SPOTS + 1
                    self.setProperty("spot", str(spot))
                    self.setProperty("mode", "dim")
                    moved_at = now

    def _show_position(self, player):
        try:
            position = player.getTime()
            total = player.getTotalTime()
        except RuntimeError:
            return  # nothing playing any more; the loop notices
        left = max(0, total - position)
        self.setProperty("position", f"{format_time(position)} of {runtime_text(total * 10_000_000)}")
        self.setProperty("left", f"{minutes_text(left)} left")
        self.setProperty("ends", f"Ends at {clock_text(datetime.now().astimezone() + timedelta(seconds=left))}")
