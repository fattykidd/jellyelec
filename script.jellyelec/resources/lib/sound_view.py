"""The Sound view: the film's sound, drawn over the picture while it plays.

A room seen from behind the seat, with every speaker of the playing track lit by how loud it
is, and Atmos or DTS:X objects where the mix puts them. The reading is done by Soundstage
(https://github.com/fattykidd/soundstage), on the server: it reads the film's own file a few
seconds ahead and hands over its speakers' levels and its objects' places. This draws them,
timed by Kodi's own playback clock, so they keep step with the picture.

The Sound key (blue, or as set in Settings), F9, the OSD's Sound button, or
RunScript(script.jellyelec,soundstage) opens it as a corner panel, then full screen, then
closes it. Back closes it too.

The drawing lives in JellyELEC's seek bar window (DialogSeekBar.xml; its part comes from
tools/sound_xml.py), which stays open while script.jellyelec.sound_mode is set. Kodi passes
keys pressed while the seek bar shows on to the player, so seeking, pausing and the rest work
as usual. This moves and lights its pool of images: two threads, one fetching from
Soundstage ahead of the playhead and one drawing about 12 times a second.
"""

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import picker, sound_room
from resources.lib.key_requests import HOME_WINDOW_ID
from resources.lib.kodi import ADDON_ID, ADDON_VERSION, log
from resources.lib.start_card import playing_audio

PREFIX = f"{ADDON_ID}.sound_"
CORNER = "corner"
FULL = "full"

# Settings (resources/settings.xml).
ENABLED_SETTING = "sound_view"
ADDRESS_SETTING = "soundstage_address"
KEY_SETTING = "sound_view_key"
SYNC_SETTING = "sound_view_sync_ms"
SOUNDSTAGE_PORT = 8098
KEYS = ("blue", "red", "green", "yellow", "none")
KEY_NAMES = {"blue": "Blue", "red": "Red", "green": "Green", "yellow": "Yellow", "none": "None (F9 only)"}
SYNC_CHOICES = tuple(range(-100, 501, 25))

# The seek bar window that holds the view, and its pools of images (tools/sound_xml.py has
# the same).
SEEK_BAR_WINDOW = 10115
SPEAKERS = 26
OBJECTS = 16
SPEAKER_GLOW, SPEAKER_DOT, SPEAKER_NAME = 2000, 2100, 2200
OBJECT_DOT, OBJECT_SHADOW = 3000, 3100

FRAMES_PER_SECOND = 20  # at most: a slow frame just makes the next one later
AHEAD_SECONDS = 8
REFILL_BELOW = 4
REQUEST_TIMEOUT_SECONDS = 20
# Sizes at the room's middle, in the full layout; the corner's are smaller.
SIZES = {FULL: 1.0, CORNER: 0.62}
SPEAKER_SIZE = 14
GLOW_SIZE = 110
OBJECT_SIZE = 84
SHADOW_SIZE = (34, 11)
SIZE_STEP = 6  # pixels
MOVE_PIXELS = 2
SHADOW_MOVE_PIXELS = 6
MOVES_PER_FRAME = 3
GLOW_STEPS = 8
TIMING_LOG_SECONDS = 10
MAX_LEAD_SECONDS = 0.25
BLUE = "00A4DC"
PURPLE = "AA5CC3"


# Settings ---------------------------------------------------------------------------------

def _setting(name):
    return xbmcaddon.Addon().getSetting(name)


def enabled():
    return _setting(ENABLED_SETTING) == "true"


def key():
    value = _setting(KEY_SETTING)
    return value if value in KEYS else "blue"


def sync_ms():
    try:
        return int(_setting(SYNC_SETTING) or 0)
    except ValueError:
        return 0


def address(server_url):
    """Soundstage's address: the one set, or else Jellyfin's server on Soundstage's port."""
    value = _setting(ADDRESS_SETTING).strip().rstrip("/")
    if value:
        return value if "://" in value else f"http://{value}"
    host = urllib.parse.urlparse(server_url).hostname or "localhost"
    return f"http://{host}:{SOUNDSTAGE_PORT}"


def summary(server_url=""):
    """For Settings: Off, or where Soundstage is looked for."""
    if not enabled():
        return "Off"
    if not server_url:
        return "On"
    return "On · " + address(server_url).split("://", 1)[-1]


def change(server_url):
    """Settings' Sound view row: off, on with Soundstage on the Jellyfin server, or on with an
    address typed in."""
    from resources.lib import keyboard

    automatic = f"{urllib.parse.urlparse(server_url).hostname or 'localhost'}:{SOUNDSTAGE_PORT}"
    options = [
        ("Off", ""),
        ("On", f"Soundstage on the Jellyfin server ({automatic})"),
        ("On, with another address", "Where Soundstage runs, such as 192.168.1.10:8098"),
    ]
    current = 0 if not enabled() else (2 if _setting(ADDRESS_SETTING).strip() else 1)
    choice = picker.choose("Sound view", options, current)
    addon = xbmcaddon.Addon()
    if choice == 0:
        addon.setSetting(ENABLED_SETTING, "false")
    elif choice == 1:
        addon.setSetting(ENABLED_SETTING, "true")
        addon.setSetting(ADDRESS_SETTING, "")
    elif choice == 2:
        typed = (keyboard.type_text("Soundstage's address", _setting(ADDRESS_SETTING) or automatic) or "").strip()
        if typed:
            addon.setSetting(ADDRESS_SETTING, typed)
            addon.setSetting(ENABLED_SETTING, "true")
    else:
        return
    _install_keymap()


def change_key():
    options = [(KEY_NAMES[k], "") for k in KEYS]
    choice = picker.choose("Sound view key", options, KEYS.index(key()))
    if choice is not None:
        xbmcaddon.Addon().setSetting(KEY_SETTING, KEYS[choice])
        _install_keymap()


def change_sync():
    values = [str(v) for v in SYNC_CHOICES]
    options = [(f"{v:+d} ms" if v else "0 ms", "Later" if v > 0 else ("Earlier" if v < 0 else "")) for v in SYNC_CHOICES]
    current = values.index(str(sync_ms())) if str(sync_ms()) in values else values.index("0")
    choice = picker.choose("Sound view sync", options, current)
    if choice is not None:
        xbmcaddon.Addon().setSetting(SYNC_SETTING, values[choice])


def _install_keymap():
    from resources.lib.keymap import install_keymap

    install_keymap()


# The view ---------------------------------------------------------------------------------

class SoundView:
    """The Sound view for one playback. cycle() opens and resizes it; close() closes it."""

    def __init__(self, client, data, source):
        self._data = data
        self._source = source or {}
        self._base = address(client.server_url)
        self._mode = None
        self._stop = threading.Event()
        self._threads = []
        self._windows = []
        self._lock = threading.Lock()
        self._stream = None
        self._seek_to = None
        self._error = ""
        self._controls = {}
        self._changes = 0  # calls that changed a control, for the timing in the log
        self._timing = _Timing()
        self._last_heard = None
        self._glow = None  # the glow property as last set
        self._shown = {}
        self._speakers = None
        self._object_count = 0

    @property
    def is_open(self):
        return self._mode is not None

    def cycle(self):
        """Closed → corner panel → full screen → closed."""
        if self._mode is None:
            self._open(CORNER)
        elif self._mode == CORNER:
            self._set_mode(FULL)
        else:
            self.close()

    def close(self):
        if self._mode is None:
            return
        self._mode = None
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)
        self._threads = []
        home = xbmcgui.Window(HOME_WINDOW_ID)
        for name in ("mode", "format", "summary", "note", "glow"):
            home.clearProperty(PREFIX + name)
        log("Sound view closed.")

    # Opening ------------------------------------------------------------------------------

    def _open(self, mode):
        self._stream = self._playing_stream()
        try:
            track = self._get("/api/track", {})
        except (OSError, ValueError) as error:
            log(f"Soundstage at {self._base} didn't answer: {error}", xbmc.LOGWARNING)
            xbmcgui.Dialog().notification(
                "Sound view", f"Soundstage didn't answer at {self._base.split('://', 1)[-1]}",
                xbmcgui.NOTIFICATION_WARNING, 5000)
            return
        home = xbmcgui.Window(HOME_WINDOW_ID)
        home.setProperty(PREFIX + "format", "  ·  ".join(track.get("badges") or [track.get("format", "")]))
        note = "Layout worked out from testing" if track.get("experimental") else ""
        home.setProperty(PREFIX + "note", note)
        home.setProperty(PREFIX + "summary", "Reading the sound…")
        self._stop = threading.Event()
        self._windows = []
        self._speakers = None
        self._set_mode(mode)
        self._threads = [threading.Thread(target=self._fetch, daemon=True), threading.Thread(target=self._draw, daemon=True)]
        for thread in self._threads:
            thread.start()
        log(f"Sound view opened: {track.get('format')}, from {self._base}.")

    def _set_mode(self, mode):
        self._mode = mode
        self._speakers = None  # placed again for the new size
        xbmcgui.Window(HOME_WINDOW_ID).setProperty(PREFIX + "mode", mode)

    def _playing_stream(self):
        """The Jellyfin index of the audio stream playing."""
        streams = self._source.get("MediaStreams") or []
        audio = playing_audio(streams)
        return audio.get("Index") if audio else None

    # Soundstage -----------------------------------------------------------------------------

    def _get(self, path, params):
        query = {"item": self._data.get("Id", ""), **params}
        if self._source.get("Id"):
            query["source"] = self._source["Id"]
        if self._stream is not None:
            query["stream"] = self._stream
        url = f"{self._base}{path}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(url, headers={"User-Agent": f"JellyELEC/{ADDON_VERSION}"})
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))

    def _fetch(self):
        """Keeps the next few seconds of sound fetched, ahead of where the film is."""
        monitor = xbmc.Monitor()
        while not self._stop.is_set() and not monitor.abortRequested():
            heard = self._heard()
            if heard is None:
                self._stop.wait(0.25)
                continue
            with self._lock:
                covered = [w for w in self._windows if w["to"] > heard]
                if covered and covered[0]["from"] > heard + 0.5:
                    # A seek back: what's fetched is all ahead. Start again from here.
                    covered = self._windows = []
                end = covered[-1]["to"] if covered else heard
            if end - heard > REFILL_BELOW:
                self._stop.wait(0.25)
                continue
            try:
                window = self._get("/api/window", {"from": f"{max(end, 0):.3f}", "seconds": AHEAD_SECONDS})
                self._error = ""
            except (OSError, ValueError) as error:
                if not self._error:
                    log(f"Soundstage didn't send the sound: {error}", xbmc.LOGWARNING)
                self._error = "Soundstage isn't answering"
                self._stop.wait(2)
                continue
            with self._lock:
                self._windows = [w for w in self._windows if w["to"] > heard - 2] + [window]
                self._windows.sort(key=lambda w: w["from"])

    def _heard(self):
        """The moment of the film being heard now: Kodi's position, less the sync."""
        try:
            return xbmc.Player().getTime() - sync_ms() / 1000.0
        except RuntimeError:
            return None

    # Drawing --------------------------------------------------------------------------------

    def _draw(self):
        """Draws about FRAMES_PER_SECOND times a second, while the seek bar window is open.

        Kodi's controls are only used while their window is open, and looked up again each time
        it opens.

        Every change to a control waits its turn with Kodi's own drawing, so a frame changes as
        little as it can: objects move only when they've moved a couple of pixels, sizes change
        in steps, and a speaker's glow has a few brightness steps."""
        frame = 1.0 / FRAMES_PER_SECOND
        last_words = 0.0
        missing_since = time.monotonic()
        warned = False
        window = None
        while not self._stop.is_set():
            started = time.monotonic()
            if not xbmc.getCondVisibility(f"Window.IsVisible({SEEK_BAR_WINDOW})"):
                window = None
            elif window is None:
                window = self._open_window()
                if window is not None:
                    # Controls are only good for this opening of the window: a control kept
                    # from before it closed points at nothing, and using it brings Kodi down.
                    self._controls = {}
                    # Every pool image starts hidden and is placed again, whatever was left.
                    self._speakers = None
                    self._last_heard = None
                    self._glow = None
                    self._hide_shown(window)
            if window is None:
                if not warned and time.monotonic() - missing_since > 5:
                    log("The Sound view's part of the seek bar isn't showing (after an update, "
                        "restart Kodi to add it).", xbmc.LOGWARNING)
                    warned = True
            else:
                missing_since = time.monotonic()
                mode = self._mode
                heard = self._heard()
                if heard is not None:
                    # A frame's changes reach the screen over the time it takes to make them, so
                    # it's drawn for a moment that far ahead.
                    heard += self._timing.lead()
                if mode and heard is not None:
                    with self._lock:
                        current = next((w for w in self._windows if w["from"] <= heard < w["to"]), None)
                    changes_before = self._changes
                    try:
                        counts = self._draw_frame(window, mode, current, heard)
                        self._timing.add(time.monotonic() - started, self._changes - changes_before, mode)
                    except RuntimeError:
                        counts = None
                        window = None  # gone under us: looked up again next frame
                    if time.monotonic() - last_words > 0.5:
                        self._words(current, counts)
                        last_words = time.monotonic()
            self._stop.wait(max(0.0, frame - (time.monotonic() - started)))

    def _open_window(self):
        """The seek bar window, if the view's part is in it."""
        try:
            window = xbmcgui.Window(SEEK_BAR_WINDOW)
            window.getControl(SPEAKER_GLOW + 1)
            return window
        except (RuntimeError, TypeError):
            return None

    def _control(self, window, control_id):
        control = self._controls.get(control_id)
        if control is None:
            control = window.getControl(control_id)
            self._controls[control_id] = control
        return control

    def _set(self, window, control_id, visible=True, rect=None, diffuse=None, label=None):
        """Changes a pool image or label, only where something differs from last time."""
        shown = self._shown.setdefault(control_id, {})
        control = self._control(window, control_id)
        if rect is not None:
            x, y, width, height = rect
            # Sizes change in steps; placed by its centre, so a size step keeps it in place.
            size = (max(SIZE_STEP, round(width / SIZE_STEP) * SIZE_STEP),
                    max(SIZE_STEP, round(height / SIZE_STEP) * SIZE_STEP))
            resized = shown.get("size") != size
            if resized:
                control.setWidth(size[0])
                control.setHeight(size[1])
                shown["size"] = size
                self._changes += 2
            centre = (x + width / 2, y + height / 2)
            last = shown.get("centre")
            if resized or last is None or max(abs(centre[0] - last[0]), abs(centre[1] - last[1])) >= MOVE_PIXELS:
                control.setPosition(round(centre[0] - size[0] / 2), round(centre[1] - size[1] / 2))
                shown["centre"] = centre
                self._changes += 1
        if diffuse is not None and shown.get("diffuse") != diffuse:
            control.setColorDiffuse(diffuse)
            shown["diffuse"] = diffuse
            self._changes += 1
        if label is not None and shown.get("label") != label:
            control.setLabel(label)
            shown["label"] = label
            self._changes += 1
        if visible is not None and shown.get("visible") != visible:
            control.setVisible(visible)
            shown["visible"] = visible
            self._changes += 1

    def _hide(self, window, control_id):
        if self._shown.get(control_id, {}).get("visible", True):
            self._set(window, control_id, visible=False)

    def _hide_shown(self, window):
        """Hides what the last opening showed, and forgets where everything was.

        Only what was shown: every change waits its turn with Kodi's drawing, and the rest are
        hidden already, or still off screen where the skin starts them."""
        shown = [control_id for control_id, state in self._shown.items() if state.get("visible")]
        self._shown = {}
        for control_id in shown:
            try:
                self._set(window, control_id, visible=False)
            except RuntimeError:
                pass

    def _draw_frame(self, window, mode, current, heard):
        """One frame. Returns (sounding objects, speakers) for the words below."""
        room = sound_room.projection(mode)
        size = SIZES[mode]
        levels = current.get("levels") if current else None
        speakers = levels["speakers"] if levels else []

        # The speakers: placed when the layout or size changes, lit every frame.
        layout = (mode, tuple(s["name"] for s in speakers))
        if layout != self._speakers:
            self._speakers = layout
            for i in range(SPEAKERS):
                if i < len(speakers):
                    x, y, nearness = room.point(*speakers[i]["at"])
                    dot = SPEAKER_SIZE * nearness * size
                    glow = GLOW_SIZE * nearness * size
                    self._set(window, SPEAKER_DOT + 1 + i, rect=(x - dot / 2, y - dot / 2, dot, dot))
                    # Lit by the skin, from the glow property: never shown or hidden here.
                    colour = PURPLE if speakers[i]["name"].startswith("LFE") else BLUE
                    self._set(window, SPEAKER_GLOW + 1 + i, visible=None,
                              rect=(x - glow / 2, y - glow / 2, glow, glow), diffuse=f"FF{colour}")
                    if mode == FULL and speakers[i]["name"]:
                        self._set(window, SPEAKER_NAME + 1 + i, rect=(x - 40, y + dot / 2 + 2, 80, 26),
                                  label=speakers[i]["name"])
                    else:
                        self._hide(window, SPEAKER_NAME + 1 + i)
                else:
                    for base in (SPEAKER_DOT, SPEAKER_NAME):
                        self._hide(window, base + 1 + i)
        row = None
        if levels and levels["levels"]:
            # The loudest moment since the last frame, so a short hit between frames still shows.
            rows = levels["levels"]
            last = len(rows) - 1
            index = min(max(int((heard - current["from"]) * levels["rate"]), 0), last)
            since = self._last_heard if self._last_heard is not None else heard
            first = min(max(int((since - current["from"]) * levels["rate"]) + 1, 0), index)
            if index - first > levels["rate"]:
                first = index  # a seek or a stall: just now
            row = [max(r[i] for r in rows[first:index + 1]) for i in range(len(rows[index]))]
        self._last_heard = heard
        # Every speaker's glow in one change: "s3g5." is speaker 3 at step 5, and the skin
        # (tools/sound_xml.py) lights each from it. One change rather than one a speaker, as
        # Kodi only takes one in each gap between its frames.
        steps = (round(_loudness(row[i]) * GLOW_STEPS) if row else 0 for i in range(len(speakers[:SPEAKERS])))
        glow = "".join(f"s{i}g{step}." for i, step in enumerate(steps, start=1) if step)
        if glow != self._glow:
            xbmcgui.Window(HOME_WINDOW_ID).setProperty(PREFIX + "glow", glow)
            self._glow = glow
            self._changes += 1

        # The objects. Each move waits its turn with Kodi's drawing, so a frame makes at most
        # MOVES_PER_FRAME of them, those furthest from where they should be first: in a busy
        # scene every object still moves a few times a second, and the frames keep coming.
        # Sizes stay the same for the view's size, so moving is all there is to do.
        places = _objects_at(current.get("objects") if current else None, heard)
        sounding = 0
        dot = OBJECT_SIZE * size
        shadow = (SHADOW_SIZE[0] * size, SHADOW_SIZE[1] * size)
        wanted = []  # (control, centre, size, the least move worth making)
        for k in range(OBJECTS):
            place = places[k] if k < len(places) else None
            if place is None:
                self._hide(window, OBJECT_DOT + 1 + k)
                self._hide(window, OBJECT_SHADOW + 1 + k)
                continue
            sounding += 1
            x, y, z = place[0], place[1], place[2]
            sx, sy, _ = room.point(x, y, z)
            wanted.append((OBJECT_DOT + 1 + k, (sx, sy), (dot, dot), MOVE_PIXELS))
            if z > 0.02:
                gx, gy, _ = room.point(x, y, 0)
                wanted.append((OBJECT_SHADOW + 1 + k, (gx, gy), shadow, SHADOW_MOVE_PIXELS))
            else:
                self._hide(window, OBJECT_SHADOW + 1 + k)
        moves = []
        for control_id, (cx, cy), (width, height), least in wanted:
            shown = self._shown.get(control_id, {})
            last = shown.get("centre")
            # Not yet showing: first, whatever else is waiting.
            distance = float("inf") if last is None or not shown.get("visible") else \
                max(abs(cx - last[0]), abs(cy - last[1]))
            if distance >= least:
                moves.append((distance, control_id, (cx - width / 2, cy - height / 2, width, height)))
        moves.sort(key=lambda move: move[0], reverse=True)
        for _, control_id, rect in moves[:MOVES_PER_FRAME]:
            self._set(window, control_id, rect=rect)
        objects = current.get("objects") if current else None
        if objects and objects.get("objects"):
            self._object_count = objects["objects"]
        return sounding, speakers

    def _words(self, current, counts):
        """The line under the room: how many objects and speakers, or what's wrong."""
        home = xbmcgui.Window(HOME_WINDOW_ID)
        if self._error:
            text = self._error
        elif current is None or counts is None:
            text = "Reading the sound…"
        else:
            sounding, speakers = counts
            overhead = sum(1 for s in speakers if s["at"][2] > 0.5)
            channels = f"{len(speakers) - overhead} channels" + (f" and {overhead} overhead" if overhead else "")
            if self._object_count:
                noun = "object" if self._object_count == 1 else "objects"
                text = f"{self._object_count} {noun}, {channels}  ·  {sounding} sounding now"
            else:
                text = channels
        home.setProperty(PREFIX + "summary", text)


def _loudness(db):
    """A level in dB as 0 (quiet) to 1 (loud), as Soundstage's page shows it."""
    return max(0.0, min(1.0, (db + 56) / 36))


def _objects_at(objects, t):
    """Each object's [x, y, z, level] at time t (None while silent), between the moments
    around t, as Soundstage's page does."""
    if not objects or not objects.get("moments"):
        return []
    moments = objects["moments"]
    if t <= moments[0]["t"]:
        return moments[0]["p"]
    low, high = 0, len(moments) - 1
    while high - low > 1:
        middle = (low + high) // 2
        if moments[middle]["t"] <= t:
            low = middle
        else:
            high = middle
    a, b = moments[low], moments[high]
    if t >= b["t"]:
        return b["p"]
    share = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
    places = []
    for pa, pb in zip(a["p"], b["p"]):
        if pa is None or pb is None:
            places.append(pa)
        else:
            places.append([v + (w - v) * share for v, w in zip(pa, pb)])
    return places


class _Timing:
    """How long frames take to draw, logged now and then: the Sound view is only as lively as
    Kodi lets it be, and this is how to tell."""

    _recent = 0.0  # kept across the log lines

    def __init__(self, mode=None):
        self._mode = mode
        self._since = time.monotonic()
        self._frames = 0
        self._seconds = 0.0
        self._slowest = 0.0
        self._changes = 0

    def lead(self):
        """How far ahead to draw: the recent average time a frame takes, within reason."""
        return min(self._recent, MAX_LEAD_SECONDS)

    def add(self, seconds, changes, mode):
        """Counts a frame drawn in mode ("corner" or "full"); each size is measured apart."""
        if mode != self._mode:
            self._write()
            self.__init__(mode)
        self._recent = 0.8 * self._recent + 0.2 * seconds
        self._frames += 1
        self._seconds += seconds
        self._slowest = max(self._slowest, seconds)
        self._changes += changes
        if time.monotonic() - self._since >= TIMING_LOG_SECONDS:
            self._write()
            self.__init__(mode)

    def _write(self):
        elapsed = time.monotonic() - self._since
        if self._frames < 2 or elapsed <= 0:
            return
        # How often Kodi itself draws the screen: what the skin-lit glows move at.
        kodi = xbmc.getInfoLabel("System.FPS") or "?"
        log(f"Sound view ({self._mode}): {self._frames / elapsed:.1f} frames a second, "
            f"{1000 * self._seconds / self._frames:.0f} ms a frame on average "
            f"(slowest {1000 * self._slowest:.0f} ms), "
            f"{self._changes / self._frames:.0f} changes a frame; Kodi drawing at {kodi} fps.")
