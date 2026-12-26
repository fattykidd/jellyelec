"""Cinema mode: trailers from your library, then the feature, like a night at the cinema.

From a film's detail page (its Cinema mode button, or Play when Settings › Cinema mode › Play
button says so), JellyELEC plays:
  1. A few trailers of other films in your libraries (the films' own local trailers, so all
     of them are films you can watch), each after a short Coming up card with its poster.
  2. Your own intro clip, if you've picked one.
  3. A Feature presentation card with the film's logo, then the film, as Play would.

While a trailer plays, the OSD has Watch later (the trailer's film goes on the Watch later list,
watch_later.py), Next trailer and Skip to the feature (playback.py passes them on here); on a Coming up card, OK starts the trailer now and Back skips to the feature.
"""

import random
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.api import JellyfinError
from resources.lib.formatting import media_badges, runtime_text
from resources.lib import watch_later
from resources.lib.key_requests import CINEMA_LATER_REQUEST, CINEMA_NEXT_REQUEST, CINEMA_SKIP_REQUEST
from resources.lib.kodi import log, screen
from resources.lib.listitems import backdrop_url, logo_url

# Add-on settings, their choices and defaults (as in settings.xml).
TRAILERS_SETTING = "cinema_trailers"
TRAILER_CHOICES = ("1", "2", "3", "4", "5")
WHICH_SETTING = "cinema_which"
UNSEEN, ANY = "Films not seen yet", "Any film"
WHICH_CHOICES = (UNSEEN, ANY)
COMING_SETTING = "cinema_coming"
COMING_CHOICES = ("Off", "3", "5", "8", "10")
FEATURE_SETTING = "cinema_feature"
INTRO_SETTING = "cinema_intro"
PLAY_SETTING = "cinema_play"
JUST_THE_FILM, CINEMA = "Just the film", "Cinema mode"
PLAY_CHOICES = (JUST_THE_FILM, CINEMA)
NOTICE_SETTING = "cinema_notice"
NOTICE_CHOICES = ("Off", "0", "2", "4", "6", "8", "10", "15")
NOTICE_LENGTH_SETTING = "cinema_notice_length"
NOTICE_LENGTH_CHOICES = ("5", "8", "10", "15", "20")
DEFAULTS = {
    TRAILERS_SETTING: "2", WHICH_SETTING: UNSEEN, COMING_SETTING: "5", PLAY_SETTING: JUST_THE_FILM,
    NOTICE_SETTING: "6", NOTICE_LENGTH_SETTING: "10",
}

# The OSD's Cinema mode buttons, and what they ask (key_requests.py).
HOME_WINDOW_ID = 10000
OSD_PROPERTY = "script.jellyelec.osd_cinema"  # "Trailer 1 of 2" while a trailer plays
NEXT_REQUEST = CINEMA_NEXT_REQUEST
SKIP_REQUEST = CINEMA_SKIP_REQUEST
LATER_REQUEST = CINEMA_LATER_REQUEST

# How many films to look at for trailers, per trailer wanted: Jellyfin counts online trailers
# too, so some turn out to have no trailer file. And the most to look at, all told.
CANDIDATES_PER_TRAILER = 6
MAX_CANDIDATES = 30
FEATURE_CARD_SECONDS = 6
# The notice at the start of each trailer: how long to wait for the trailer to show. When it
# comes, and how long it stays, are settings: a projector or TV can take a few seconds to show
# the picture after the switch to the trailer's format.
ANNOUNCE_WAIT_SECONDS = 15
CINEMA_ICON = xbmcgui.NOTIFICATION_INFO
POSTER_HEIGHT = 600
# Titles longer than this take two lines on the Coming up card (about what fits at its size).
TITLE_LINE_CHARACTERS = 16
FEATURE_FADE_SECONDS = 1

# What a card returns.
START, SKIP = "start", "skip"


# Settings ------------------------------------------------------------------------------

def setting(setting_id):
    value = xbmcaddon.Addon().getSetting(setting_id)
    choices = {TRAILERS_SETTING: TRAILER_CHOICES, WHICH_SETTING: WHICH_CHOICES,
               COMING_SETTING: COMING_CHOICES, PLAY_SETTING: PLAY_CHOICES,
               NOTICE_SETTING: NOTICE_CHOICES, NOTICE_LENGTH_SETTING: NOTICE_LENGTH_CHOICES}[setting_id]
    return value if value in choices else DEFAULTS[setting_id]


def feature_card_enabled():
    return xbmcaddon.Addon().getSettingBool(FEATURE_SETTING)


def toggle_feature_card():
    addon = xbmcaddon.Addon()
    addon.setSettingBool(FEATURE_SETTING, not addon.getSettingBool(FEATURE_SETTING))


def play_button_uses_cinema():
    return setting(PLAY_SETTING) == CINEMA


def intro_clip():
    return xbmcaddon.Addon().getSetting(INTRO_SETTING)


def intro_summary():
    path = intro_clip()
    return path.rstrip("/").rsplit("/", 1)[-1] if path else "None"


def choose_intro_clip():
    """Pick a video file on the box (or a share) to play before the feature, or clear it."""
    addon = xbmcaddon.Addon()
    if intro_clip():
        keep = xbmcgui.Dialog().contextmenu(["Choose another clip", "No intro clip"])
        if keep == 1:
            addon.setSetting(INTRO_SETTING, "")
            return
        if keep != 0:
            return
    path = xbmcgui.Dialog().browse(1, "Your own intro clip", "video", "", False, False, intro_clip())
    if path and path != intro_clip():
        addon.setSetting(INTRO_SETTING, path)


def coming_summary():
    value = setting(COMING_SETTING)
    return "Off" if value == "Off" else f"{value} seconds"


def notice_summary():
    value = setting(NOTICE_SETTING)
    if value == "Off":
        return "Off"
    return "As the trailer starts" if value == "0" else f"{value} seconds in"


def notice_length_summary():
    return f"{setting(NOTICE_LENGTH_SETTING)} seconds"


def notice_labels():
    return [("Off", "") if value == "Off" else
            ("As the trailer starts", "") if value == "0" else (f"{value} seconds in", "")
            for value in NOTICE_CHOICES]


def notice_length_labels():
    return [(f"{value} seconds", "") for value in NOTICE_LENGTH_CHOICES]


def trailers_labels():
    return [(f"{value} trailer{'' if value == '1' else 's'}", "") for value in TRAILER_CHOICES]


def which_labels():
    return [(UNSEEN, "Trailers of films you haven't watched; others if there aren't enough"),
            (ANY, "Trailers of any film in your libraries")]


def coming_labels():
    return [("Off: straight into each trailer", "") if value == "Off" else (f"{value} seconds", "")
            for value in COMING_CHOICES]


def play_labels():
    return [(JUST_THE_FILM, "Play starts the film; Cinema mode is its own button"),
            (CINEMA, "Play starts with trailers when the film starts from the beginning")]


# Playing ----------------------------------------------------------------------------------

def play_cinema(client, film):
    """Trailers, then the intro clip and the Feature presentation card, then the film.
    Returns once the film (and anything Up Next went on to) has finished."""
    from resources.lib.playback import play  # playback brings in the player; load it when needed

    xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
    try:
        trailers = _pick_trailers(client, film, int(setting(TRAILERS_SETTING)))
    finally:
        xbmc.executebuiltin("Dialog.Close(busydialognocancel)")
    log(f"Cinema mode: {len(trailers)} trailer(s) before {film.get('Name')}.")
    coming_seconds = 0 if setting(COMING_SETTING) == "Off" else int(setting(COMING_SETTING))
    home = xbmcgui.Window(HOME_WINDOW_ID)
    skipped = False
    for number, (trailer_film, trailer) in enumerate(trailers, start=1):
        then = trailers[number][0].get("Name", "") if number < len(trailers) else film.get("Name", "")
        if coming_seconds and _show_card(client, "coming", trailer_film, film, number, len(trailers),
                                         then, coming_seconds) == SKIP:
            skipped = True
            break
        home.setProperty(OSD_PROPERTY, "  ·  ".join(
            part for part in (trailer_film.get("Name", ""), f"Trailer {number} of {len(trailers)}") if part))
        _requests.clear()
        _playing.update(client=client, film=trailer_film)
        if setting(NOTICE_SETTING) != "Off":
            _announce_when_playing(f"Cinema mode  ·  Trailer {number} of {len(trailers)}")
        try:
            play(client, trailer, start_seconds=0)
        finally:
            home.clearProperty(OSD_PROPERTY)
            _playing.update(client=None, film=None)
        if SKIP_REQUEST in _requests:
            skipped = True
            break
    if not skipped and intro_clip():
        _play_intro_clip()
    if feature_card_enabled():
        _show_card(client, "feature", film, film, 0, 0, "", FEATURE_CARD_SECONDS)
    play(client, film, start_seconds=0)


# The OSD's buttons, from playback.py while a trailer plays, and the trailer's film.
_requests = set()
_playing = {"client": None, "film": None}


def handle_request(request, player):
    """Watch later, Next trailer or Skip to the feature, from the OSD. True if the request was
    one of them."""
    if request == LATER_REQUEST:
        _put_by_for_later()
        return True
    if request not in (NEXT_REQUEST, SKIP_REQUEST):
        return False
    _requests.add(request)
    player.stop()
    return True


def _put_by_for_later():
    """Watch later on the OSD: the trailer's film goes on the list, and the trailer plays on."""
    client, film = _playing["client"], _playing["film"]
    if client is None or not film:
        return
    name = film.get("Name", "")
    try:
        added = watch_later.add(client, film["Id"])
    except JellyfinError as error:
        log(f"Couldn't put {film.get('Id')} on Watch later: {error}", xbmc.LOGWARNING)
        xbmcgui.Dialog().notification(watch_later.NAME, "Couldn't save that to Jellyfin.",
                                      xbmcgui.NOTIFICATION_WARNING, 4000, False)
        return
    message = f"{name} is in your Watch later list" if added else f"{name} is already in Watch later"
    xbmcgui.Dialog().notification(watch_later.NAME, message, CINEMA_ICON, 4000, False)


def _announce_when_playing(heading):
    """Once the trailer is up, a corner notice that the OSD has Next trailer and Skip to the
    feature: they're easy to miss otherwise. In the background, as play() blocks."""
    def announce():
        monitor = xbmc.Monitor()
        delay = int(setting(NOTICE_SETTING))
        length = int(setting(NOTICE_LENGTH_SETTING))
        for _check in range(int(ANNOUNCE_WAIT_SECONDS / 0.25)):
            if xbmc.getCondVisibility("Player.HasVideo + Window.IsActive(fullscreenvideo)"):
                if monitor.waitForAbort(delay) or not xbmc.getCondVisibility("Player.HasVideo"):
                    return
                xbmcgui.Dialog().notification(
                    heading, "Press OK to skip ahead",
                    CINEMA_ICON, length * 1000, False)
                return
            if monitor.waitForAbort(0.25):
                return
    threading.Thread(target=announce, daemon=True).start()


def _pick_trailers(client, film, count):
    """[(film, its trailer)] for count other films in the libraries, at random."""
    unseen_first = setting(WHICH_SETTING) == UNSEEN
    picked = []
    seen_ids = {film["Id"]}
    for unseen in ((True, None) if unseen_first else (None,)):
        if len(picked) >= count:
            break
        try:
            candidates = client.get_movies_with_trailers(min(count * CANDIDATES_PER_TRAILER, MAX_CANDIDATES), unseen)
        except JellyfinError as error:
            log(f"Cinema mode couldn't look for trailers: {error}", xbmc.LOGWARNING)
            return picked
        # Films Jellyfin says have a trailer file first, when it says.
        random.shuffle(candidates)
        candidates.sort(key=lambda candidate: not candidate.get("LocalTrailerCount"))
        for candidate in candidates:
            if len(picked) >= count:
                break
            if candidate["Id"] in seen_ids:
                continue
            seen_ids.add(candidate["Id"])
            try:
                trailers = client.get_local_trailers(candidate["Id"])
            except JellyfinError:
                continue
            if trailers:
                picked.append((candidate, trailers[0]))
    return picked


def _play_intro_clip():
    from resources.lib.playback import stop_and_wait, wait_for_video  # loaded when needed

    player, monitor = xbmc.Player(), xbmc.Monitor()
    player.play(intro_clip())
    if not wait_for_video(player, monitor):
        log(f"Cinema mode: couldn't play the intro clip {intro_clip()}.", xbmc.LOGWARNING)
        return
    while player.isPlayingVideo():
        if monitor.waitForAbort(0.25):
            stop_and_wait(player, monitor)
            return


def _show_card(client, kind, shown, film, number, total, then, seconds):
    window = CinemaCard(*screen("jellyelec-cinema.xml"))
    window.client = client
    window.kind = kind
    window.shown = shown
    window.film = film
    window.number = number
    window.total = total
    window.then = then
    window.seconds = seconds
    window.doModal()
    result = window.result
    del window
    return result


class CinemaCard(xbmcgui.WindowXMLDialog):
    """A Coming up card before a trailer, or the Feature presentation card before the film.
    Counts down, then closes. Coming up: OK starts now, Back skips to the feature."""

    client = None
    kind = "coming"
    shown = None
    film = None
    number = total = 0
    then = ""
    seconds = 5

    def onInit(self):
        self.result = START
        self._stop = threading.Event()
        shown = self.shown
        self.setProperty("kind", self.kind)
        self.setProperty("title", shown.get("Name", ""))
        poster_tag = (shown.get("ImageTags") or {}).get("Primary")
        self.setProperty("poster", self.client.image_url(shown["Id"], "Primary", poster_tag, max_height=POSTER_HEIGHT)
                         if poster_tag else "")
        self.setProperty("logo", logo_url(self.client, shown) or "")
        self.setProperty("fanart", backdrop_url(self.client, shown) or "")
        self.setProperty("title_lines", "1" if len(shown.get("Name", "")) <= TITLE_LINE_CHARACTERS else "2")
        if self.kind == "coming":
            meta = [str(shown["ProductionYear"])] if shown.get("ProductionYear") else []
            if shown.get("RunTimeTicks"):
                meta.append(runtime_text(shown["RunTimeTicks"]))
            seen = (shown.get("UserData") or {}).get("Played")
            meta.append("In your library, seen before" if seen else "In your library, not seen yet")
            self.setProperty("meta", "  ·  ".join(meta))
            self.setProperty("count", f"Trailer {self.number} of {self.total}")
            self.setProperty("then", f"Then: {self.then}" if self.then else "")
        else:
            meta = [str(shown["ProductionYear"])] if shown.get("ProductionYear") else []
            if shown.get("RunTimeTicks"):
                meta.append(runtime_text(shown["RunTimeTicks"]))
            meta.extend(media_badges(shown)[:3])
            self.setProperty("meta", "  ·  ".join(meta))
        threading.Thread(target=self._count_down, daemon=True).start()

    def onAction(self, action):
        if action.getId() in (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU):
            self.result = SKIP if self.kind == "coming" else START
            self._finish()
        elif action.getId() in (xbmcgui.ACTION_SELECT_ITEM, xbmcgui.ACTION_PLAYER_PLAY):
            self._finish()

    def _count_down(self):
        end = time.monotonic() + self.seconds
        while not self._stop.is_set():
            left = end - time.monotonic()
            if left <= 0:
                break
            self.setProperty("countdown", str(int(left) + 1))
            self._stop.wait(min(0.25, left))
        if self.kind == "feature" and not self._stop.is_set():
            self.setProperty("fading", "true")  # the skin fades to black
            self._stop.wait(FEATURE_FADE_SECONDS)
        self._finish()

    def _finish(self):
        if not self._stop.is_set():
            self._stop.set()
            self.close()
