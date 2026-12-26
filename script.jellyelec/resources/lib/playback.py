"""Play movies, episodes, trailers and extras through Kodi's player, and keep Jellyfin up to date.

Kodi plays the original file streamed from the server (no transcoding), so
CoreELEC's Dolby Vision, FEL and audio passthrough handling all apply. Episodes get Up Next and
Skip intro (up_next.py), and films in a collection Up Next; the next episode or film follows on
when Up Next says so.
"""

import uuid

import xbmc

from resources.lib import (
    cinema_mode, osd_info, player_controls, player_tracks, popups, sound_view, track_choice,
    unfinished_playback, versions,
)
from resources.lib.start_card import StartCard
from resources.lib.sound_view import SoundView
from resources.lib.up_next import EpisodeExtras
from resources.lib.api import TICKS_PER_SECOND, JellyfinError
from resources.lib.chapters import STOP, KodiChapter, choose_chapter, jump_to_kodi_chapter
from resources.lib.formatting import format_time
from resources.lib.jsonrpc import JsonRpcError
from resources.lib.key_requests import (
    AUDIO_REQUEST,
    CHAPTERS_REQUEST,
    SKIP_INTRO_REQUEST,
    SOUND_REQUEST,
    SUBTITLES_REQUEST,
    clear_requests,
    take_request,
)
from resources.lib.kodi import log, notify
from resources.lib.listitems import media_item

START_TIMEOUT_SECONDS = 30
PROGRESS_INTERVAL_SECONDS = 10

# Within this many seconds of the end, playback stopping counts as the file ending.
END_SECONDS = 3

# Playback is checked four times a second, so Back opens the chapter list promptly.
CHECK_SECONDS = 0.25
CHECKS_PER_SECOND = 4


def play(client, data, start_seconds=None):
    """Play a movie, episode, trailer or extra. Returns once playback has finished, including
    any next episodes or films Up Next went on to.

    start_seconds: where to start. Leave it out to ask the user whether to resume.
    """
    carried = None  # the tracks of the episode before, for Up Next to carry on
    while data is not None:
        data, carried, start_seconds = _play_one(client, data, start_seconds, carried)


def _play_one(client, data, start_seconds, carried=None):
    """Play one item. Returns the next episode or film to play, if Up Next started it (or
    None), the tracks to carry on to it (or None), and where to start it.

    carried: the tracks the episode before played with (track_choice.playing_tracks()).
    """
    if start_seconds is None:
        start_seconds = _ask_start_position(data)
        if start_seconds is None:
            return None, None, 0

    try:
        info = client.get_playback_info(data["Id"])
    except JellyfinError as error:
        log(f"Couldn't get playback info for {data['Id']}: {error}", xbmc.LOGWARNING)
        notify("Couldn't get playback details from the server.")
        return None, None, 0

    sources = info.get("MediaSources") or []
    if not sources:
        notify("The server has no playable file for this item.")
        return None, None, 0
    source = _pick_source(sources, data["Id"])

    session = PlaybackSession(
        client,
        data,
        source,
        item_id=data["Id"],
        media_source_id=source["Id"],
        play_session_id=info.get("PlaySessionId") or uuid.uuid4().hex,
    )
    url = client.stream_url(data["Id"], source["Id"], session.play_session_id, source.get("Container"))

    item = media_item(client, data)
    item.setPath(url)
    if start_seconds:
        item.setProperty("StartOffset", f"{start_seconds:.3f}")
    external = track_choice.external_subtitle(data["Id"], source)
    if external is not None:
        item.setSubtitles([client.subtitle_url(data["Id"], source["Id"], external["Index"],
                                               (external.get("Codec") or "").lower())])

    log(f"Playing {data.get('Name')} ({data['Id']}) from {format_time(start_seconds)}.")
    session.run(item, url, start_seconds, carried)
    extras = session.extras
    if extras is not None and extras.play_next:
        log(f"Up next: {extras.next_episode.get('Name')}.")
        # An episode's tracks carry on to the next; each film keeps its own.
        keep = extras.next_film is None and track_choice.keep_for_next_episode()
        return extras.next_episode, session.tracks if keep else None, extras.next_start
    return None, None, 0


def _pick_source(sources, item_id):
    """The version picked on the details screen, or else the server's first."""
    remembered = versions.remembered_source_id(item_id)
    source = next((source for source in sources if source.get("Id") == remembered), sources[0])
    if len(sources) > 1:
        log(f"Playing version {source.get('Name') or source.get('Id')} of {len(sources)}.")
    return source


class PlaybackSession:
    """One playback of one item: starts it, watches it, and reports to Jellyfin."""

    def __init__(self, client, data, source, item_id, media_source_id, play_session_id):
        self.client = client
        self.data = data
        self.source = source
        self.item_id = item_id
        self.media_source_id = media_source_id
        self.play_session_id = play_session_id
        self._player = xbmc.Player()
        self._monitor = xbmc.Monitor()
        self.extras = None  # Up Next and Skip intro, once playing
        self.start_card = None  # the media badge card, once playing
        self.sound = None  # the Sound view, once playing
        self.tracks = None  # the tracks playing, as last noted (track_choice.playing_tracks())
        self.seek_bar = None  # the Jellyfin web style's credits mark and chapter preview

    def run(self, item, url, start_seconds, carried=None):
        clear_requests()
        osd_info.show(self.client, self.data, self.source)
        self.seek_bar = player_controls.SeekBarExtras(self.client, self.data)
        try:
            self._player.play(url, item)
            if not wait_for_video(self._player, self._monitor):
                notify("Couldn't play this file.")
                return

            position = start_seconds
            self._report("start", position)
            if carried:
                track_choice.carry_on(carried)
            else:
                track_choice.apply(self.item_id, self.source)
            self.extras = EpisodeExtras(self.client, self.data, self._player)
            self.start_card = StartCard(self.data, self.source)
            self.sound = SoundView(self.client, self.data, self.source)
            # The OSD's Sound button shows with the Sound view on.
            osd_info.set_sound_enabled(sound_view.enabled())
            position, total = self._watch(position)
            if total and position >= total - END_SECONDS:
                self.extras.ended()
            self._report("stopped", position)
            log(f"Playback stopped at {format_time(position)}.")
        finally:
            if self.extras is not None:
                self.extras.close()
            if self.start_card is not None:
                self.start_card.close()
            if self.sound is not None:
                self.sound.close()
            osd_info.set_sound_enabled(False)
            osd_info.clear()
            self.seek_bar.close()
            clear_requests()

    def _watch(self, position):
        """Report progress until playback ends. Returns the last known position and the
        length, in seconds."""
        was_paused = False
        checks_since_report = 0
        total = 0.0
        while self._player.isPlayingVideo():
            try:
                position = self._player.getTime()
                total = self._player.getTotalTime()
            except RuntimeError:
                break

            if self._back_pressed():
                if self.sound is not None and self.sound.is_open:
                    # Back closes the Sound view first; the chapters come with the next Back.
                    self.sound.close()
                    go_fullscreen(self._monitor)
                else:
                    self._show_chapters(position)
                continue
            self._handle_request(position)

            is_paused = xbmc.getCondVisibility("Player.Paused")
            self.extras.update(position, total, is_paused)
            self.seek_bar.update(total, self.extras.credits)
            if self.start_card is not None:
                self.start_card.update(position, is_paused)
            if checks_since_report >= PROGRESS_INTERVAL_SECONDS * CHECKS_PER_SECOND or is_paused != was_paused:
                self._report("progress", position, is_paused)
                self.tracks = track_choice.playing_tracks() or self.tracks
                checks_since_report = 0
                was_paused = is_paused

            if self._monitor.waitForAbort(CHECK_SECONDS):
                break
            checks_since_report += 1
        return position, total

    # The OSD's buttons, Back and the chapter list ---------------------------------------

    def _handle_request(self, position):
        """Chapters, Audio, Subtitles or Sound, picked on the OSD or with their keys."""
        request = take_request()
        if cinema_mode.handle_request(request, self._player):
            return  # Next trailer or Skip to the feature: this trailer stops
        if request == SOUND_REQUEST:
            self._toggle_sound()
            return
        if request and self.sound is not None:
            # A panel over the picture: the Sound view gives way.
            self.sound.close()
        return_to = osd_info.take_return_button() if request else ""
        jumped = False
        try:
            if request == CHAPTERS_REQUEST:
                jumped = self._show_chapters(position)
            elif request == AUDIO_REQUEST:
                with osd_info.panel_open():
                    player_tracks.choose_audio(self.source)
            elif request == SUBTITLES_REQUEST:
                with osd_info.panel_open():
                    player_tracks.choose_subtitles(self.source)
            elif request == SKIP_INTRO_REQUEST:
                self.extras.skip_intro()
        except JsonRpcError as error:
            log(f"Couldn't list the tracks: {error}", xbmc.LOGWARNING)
        if return_to and not jumped and self._player.isPlayingVideo():
            self._reopen_osd(return_to)

    def _reopen_osd(self, button):
        """Back on the OSD, on the button that opened the panel, as Back from a panel should
        go one step back rather than out to the video."""
        xbmc.executebuiltin("ActivateWindow(videoosd)")
        for _ in range(20):
            if xbmc.getCondVisibility("Window.IsActive(videoosd)"):
                xbmc.executebuiltin(f"SetFocus({button})")
                return
            if self._monitor.waitForAbort(0.05):
                return

    def _toggle_sound(self):
        """The Sound view: opened as a corner panel, then full screen, then closed."""
        if not sound_view.enabled():
            notify("The Sound view is off: Settings › Picture and Sound › Sound view.")
            return
        if self.sound is not None:
            self.sound.cycle()

    def _back_pressed(self):
        """True if Back took Kodi out of full-screen while the video is still playing.

        Watching for this, rather than for the key itself, works for every remote: the
        Unfolded Circle integration, for one, sends Back as a command that no key map sees.
        """
        if xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)"):
            return False
        # At the end of a file Kodi leaves full-screen just before it stops; a moment's
        # wait tells that apart from Back.
        if self._monitor.waitForAbort(0.5):
            return False
        return self._player.isPlayingVideo() and not xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)")

    def _show_chapters(self, position):
        """The chapter list. True if it moved playback (a jump, or Stop)."""
        go_fullscreen(self._monitor)
        with osd_info.panel_open():
            choice = choose_chapter(self.client, self.data, position)
        if choice == STOP:
            log("Stopped from the chapter list.")
            self._player.stop()
        elif isinstance(choice, KodiChapter):
            log(f"Jumping to Kodi's chapter {choice.number}.")
            jump_to_kodi_chapter(choice.number, self._monitor)
        elif choice is not None:
            log(f"Jumping to the chapter at {format_time(choice)}.")
            self._player.seekTime(choice)
        return choice is not None

    def _report(self, event, position_seconds, is_paused=False):
        """Tell the server. A failed report is logged but never interrupts playback."""
        ticks = position_seconds * TICKS_PER_SECOND
        ids = (self.item_id, self.media_source_id, self.play_session_id)
        # Kept on the box too, so a crash mid-film can still be reported next time.
        if event == "stopped":
            unfinished_playback.clear()
        else:
            unfinished_playback.note(*ids, ticks)
        try:
            if event == "start":
                self.client.report_playback_start(*ids, ticks)
            elif event == "progress":
                self.client.report_playback_progress(*ids, ticks, is_paused)
            else:
                self.client.report_playback_stopped(*ids, ticks)
        except JellyfinError as error:
            log(f"Couldn't report playback {event}: {error}", xbmc.LOGWARNING)


# Helpers ------------------------------------------------------------------------

def wait_for_video(player, monitor, fullscreen=True):
    """Wait for video to start, then (unless told not to) make it full-screen.

    Returns False if it never starts.
    """
    waited = 0.0
    while not player.isPlayingVideo():
        if monitor.waitForAbort(0.25):
            return False
        waited += 0.25
        if waited >= START_TIMEOUT_SECONDS:
            log("Playback didn't start in time.", xbmc.LOGWARNING)
            return False
    if fullscreen:
        go_fullscreen(monitor)
    return True


def go_fullscreen(monitor, timeout_seconds=5):
    """Switch to full-screen video, retrying while Kodi refuses (it does while a busy dialog is up)."""
    waited = 0.0
    while not xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)"):
        if waited >= timeout_seconds:
            log("Couldn't switch to full-screen video.", xbmc.LOGWARNING)
            return
        xbmc.executebuiltin("ActivateWindow(fullscreenvideo)")
        if monitor.waitForAbort(0.5):
            return
        waited += 0.5


def stop_and_wait(player, monitor, timeout_seconds=5):
    """Stop playback and wait for it to finish, so the old connection closes before a new one opens."""
    player.stop()
    waited = 0.0
    while player.isPlaying() and waited < timeout_seconds:
        if monitor.waitForAbort(0.25):
            return
        waited += 0.25


def _ask_start_position(data):
    """Offer to resume if there's a saved position. Returns seconds, or None if cancelled."""
    ticks = (data.get("UserData") or {}).get("PlaybackPositionTicks") or 0
    if not ticks:
        return 0
    seconds = ticks / TICKS_PER_SECOND
    choice = popups.contextmenu([f"Resume from {format_time(seconds)}", "Play from beginning"], heading=data.get("Name", ""))
    if choice < 0:
        return None
    return seconds if choice == 0 else 0
