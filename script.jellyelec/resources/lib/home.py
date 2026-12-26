"""The home screen: library bar, spotlight and stacked poster rows.

While the library bar has focus, the spotlight shows a few random unwatched titles from the
library in turn, changing every SPOTLIGHT_SECONDS. Once focus moves into the rows, it shows
the focused poster instead.
"""

import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone

import xbmc
import xbmcgui

from resources.lib import appliance, go_home, recent_channels, storage, watch_later
from resources.lib.api import JellyfinError
from resources.lib.detail import show_details
from resources.lib.formatting import ends_at_text, episode_line, programme_meta, spotlight_meta
from resources.lib.kodi import ADDON_NAME, log
from resources.lib.library import show_library
from resources.lib.live_tv import show_live_tv
from resources.lib.search import show_search
from resources.lib.library_bar import FIRST_BUTTON_ID, LibraryBar
from resources.lib.playback import play
from resources.lib import media_details, weather
from resources.lib.listitems import (
    PLAYABLE_TYPES,
    backdrop_url,
    channel_card_item,
    channel_logo_url,
    logo_url,
    media_item,
    program_image_url,
)
from resources.lib.settings_screen import SIGN_OUT, show_settings
from resources.lib.something_to_watch import show_something_to_watch

# Control IDs, matching jellyelec-home.xml. The library bar's are in library_bar.py.
SETTINGS_BUTTON = 110
SEARCH_BUTTON = 120
SOMETHING_BUTTON = 140
SPOTLIGHT_BUTTONS = 130
PLAY_BUTTON = 131
INFO_BUTTON = 132
SPOTLIGHT_BUTTON_IDS = (PLAY_BUTTON, INFO_BUTTON)
MOVES = (xbmcgui.ACTION_MOVE_UP, xbmcgui.ACTION_MOVE_DOWN, xbmcgui.ACTION_MOVE_LEFT, xbmcgui.ACTION_MOVE_RIGHT)
RECENT_CHANNELS_ROW = 230
CONTINUE_WATCHING_ROW = 200
NEXT_UP_ROW = 205
WATCH_LATER_ROW = 215
RECENTLY_ADDED_ROW = 210
RANDOM_ROW = 220
ROWS = (RECENT_CHANNELS_ROW, CONTINUE_WATCHING_ROW, NEXT_UP_ROW, WATCH_LATER_ROW, RECENTLY_ADDED_ROW, RANDOM_ROW)

# The item type each library holds, as Jellyfin names it.
LIBRARY_ITEM_TYPES = {"movies": "Movie", "tvshows": "Series"}
LIVE_TV = "livetv"
CHANNEL_TYPE = "TvChannel"
SEASON_TYPE = "Season"

# Live TV's home page has only the Recent channels row; until a channel has been watched,
# this message stands in for it.
LIVE_TV_MESSAGE = "Press OK to open Live TV. Channels you watch will show up here."
# The spotlight's picture of a programme: as wide as the fanart it stands in for.
PROGRAM_BACKDROP_WIDTH = 1280
# The cycling spotlight: how many titles it takes turns with, how long each stays, and how
# long it takes to fade out before the next one fades in.
SPOTLIGHT_TITLES = 10
SPOTLIGHT_SECONDS = 9
# How often the weather icon is looked at again, in seconds.
WEATHER_CHECK_SECONDS = 15
SPOTLIGHT_FADE_SECONDS = 0.3

CLOSE_ACTIONS = (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU)


class HomeWindow(xbmcgui.WindowXML):
    """Set client and connection before calling doModal().

    When it closes, next_step says what app.py should do: settings_screen.SIGN_OUT,
    RUN_SETUP, EXIT_TO_KODI or BROWSE_ADDONS, or None to leave JellyELEC.
    """

    client = None
    connection = None
    next_step = None

    _loaded = False
    _library_id = None
    _row_data = None  # {row ID: {item ID: Jellyfin data}}

    # Kodi events ------------------------------------------------------------------

    def onInit(self):
        # onInit runs again whenever a dialog closes over this window; load only once.
        if not self._loaded:
            self._loaded = True
            go_home.arrived()  # nothing left over from a Home pressed before a restart
            self._row_data = {row: {} for row in ROWS}
            self._bar = self._make_bar()
            self.setProperty("weather_icon", weather.icon())
            self._media = media_details.MediaInfoLoader(self.client, self._show_media_info)
            self._spot_id = None
            self._spot_source = None  # the library and item type the spotlight's titles come from
            self._spot_data = None  # the Jellyfin data the spotlight shows, for its buttons
            self._spotlight = []  # the titles the spotlight takes turns with, for this library
            self._spot_index = 0
            self._spot_shown_at = time.monotonic()
            self._covered = 0  # how many of JellyELEC's screens are open over this one
            self._last_focus = None  # what had focus after the last key press
            self._moved_focus_to = None  # where this key press sent focus (see onAction)
            self._open = True
            self._load_libraries()
            threading.Thread(target=self._cycle_spotlight, name="JellyELEC spotlight", daemon=True).start()

    def close(self):
        self._open = False
        super().close()

    def _make_bar(self):
        """What picks the library: the bar along the top (HT Black has a menu instead)."""
        return LibraryBar(self)

    def onAction(self, action):
        # Kodi has already moved focus for this key by the time it gets here, so what had focus
        # before is kept from the last time round.
        before = self._last_focus
        self._moved_focus_to = None
        try:
            self._handle_action(action.getId(), before)
        finally:
            # Kodi applies setFocusId a moment later, so where this code sent focus is taken
            # from _move_focus rather than asked for.
            self._last_focus = self._moved_focus_to or self.getFocusId()

    def _move_focus(self, control_id):
        self.setFocusId(control_id)
        self._moved_focus_to = control_id

    def _handle_action(self, action_id, before):
        self._spot_shown_at = time.monotonic()  # a key press restarts the spotlight's wait
        if action_id in CLOSE_ACTIONS:
            self._go_back()
            return
        if action_id == xbmcgui.ACTION_CONTEXT_MENU:
            # Home on the remote (go_home.py): already home, so to the menu. (Sign out is in
            # Settings.)
            self._show_menu_after_home()
            return

        # Kodi refreshes the weather now and then; picking up a change on the next key press is
        # soon enough, and cheap.
        self.setProperty("weather_icon", weather.icon())

        focus = self.getFocusId()
        if action_id in MOVES and focus in SPOTLIGHT_BUTTON_IDS and before in SPOTLIGHT_BUTTON_IDS:
            # The buttons don't move focus themselves (the skin points them at themselves), so
            # every move from them is decided here, from the button the key was pressed on.
            self._move_from_spotlight_buttons(before, action_id)
        elif self._bar.follow_focus(focus):
            self._show_selected_library()
        elif focus in ROWS:
            self._update_spotlight(focus)
        elif focus in SPOTLIGHT_BUTTON_IDS and before in ROWS:
            # Up from the rows: back to the spotlight's own titles.
            self._update_spotlight()

    def onClick(self, control_id):
        self._handle_click(control_id)
        self._finish_home_key()

    def _handle_click(self, control_id):
        with self._covered_by_another_screen():
            if control_id == SETTINGS_BUTTON:
                self._open_settings()
            elif control_id == SEARCH_BUTTON:
                show_search(self.client)
                self._refresh_rows()
                self.setFocusId(SEARCH_BUTTON)
            elif control_id == SOMETHING_BUTTON:
                show_something_to_watch(self.client)
                self._refresh_rows()
                self.setFocusId(SOMETHING_BUTTON)
            elif self._bar.owns(control_id):
                self._bar.follow_focus(control_id)
                self._open_selected_library()
            elif control_id in ROWS:
                self._open_selected_item(control_id)
            elif control_id in SPOTLIGHT_BUTTON_IDS:
                self._use_spotlight(control_id)
        self._last_focus = self.getFocusId()

    @contextmanager
    def _covered_by_another_screen(self):
        """While a screen opened from here is showing, the spotlight stays as it is."""
        self._covered += 1
        try:
            yield
        finally:
            self._covered -= 1
            self._spot_shown_at = time.monotonic()
            if go_home.arrived():
                self._home_key = True  # Home was pressed on a screen opened from here

    _home_key = False

    def _finish_home_key(self):
        """After a screen opened from here closes: if it was Home that closed it, show the menu.
        True if so."""
        if not self._home_key:
            return False
        self._home_key = False
        self._show_menu_after_home()
        return True

    def _show_menu_after_home(self):
        """Home: the library bar, on the library you were in."""
        self._bar.focus()
        self._update_spotlight()
        self._last_focus = self.getFocusId()

    # Libraries ------------------------------------------------------------------

    def _load_libraries(self):
        try:
            libraries = [
                library
                for library in self.client.get_libraries()
                if library.get("CollectionType") in LIBRARY_ITEM_TYPES
                or library.get("CollectionType") == LIVE_TV
            ]
        except JellyfinError as error:
            log(f"Couldn't load libraries: {error}", xbmc.LOGWARNING)
            self._notify("Couldn't load your libraries.")
            libraries = []

        self._bar.fill(libraries)
        # Left from Something to watch goes round to the last library (Right from Settings goes
        # to the first).
        self._bar.wrap_around(SOMETHING_BUTTON)
        self._show_selected_library()
        # With no libraries, Settings is the way to sort the box out.
        if libraries:
            self._bar.focus()
        else:
            self.setFocusId(SETTINGS_BUTTON)

    def _selected_library(self):
        """The selected library's data from Jellyfin, or None."""
        return self._bar.selected

    def _show_selected_library(self):
        """Load the rows when the selected library changes."""
        self._show_library(self._selected_library())

    def _show_library(self, library):
        """Load the rows for a library tile, unless they're already showing."""
        if library is None or library["Id"] == self._library_id:
            return
        self._library_id = library["Id"]
        self._load_rows(library)
        self._update_spotlight()

    def _load_rows(self, library, keep_random=False):
        """Fill the rows for a library. keep_random leaves the Random row as it is."""
        library_id = library["Id"]
        collection_type = library.get("CollectionType", "")
        if collection_type == LIVE_TV:
            self._spotlight = []  # Live TV's spotlight is its most recent channel
            self.setProperty("empty_message", LIVE_TV_MESSAGE)
            self._fill_row(RECENT_CHANNELS_ROW, self._recent_channels, make_item=self._channel_card)
            for row in ROWS:
                if row != RECENT_CHANNELS_ROW:
                    self._fill_row(row, lambda: [])
            return

        self.setProperty("empty_message", "Nothing to show in this library yet.")
        item_type = LIBRARY_ITEM_TYPES[collection_type]
        is_tv = item_type == "Series"

        self._fill_row(RECENT_CHANNELS_ROW, lambda: [])
        if not keep_random:
            self._load_spotlight(library_id, item_type)
        self._fill_row(CONTINUE_WATCHING_ROW, lambda: self.client.get_resume_items(library_id))
        self._fill_row(NEXT_UP_ROW, lambda: self.client.get_next_up_items(library_id) if is_tv else [])
        # Watch later is one list across the server, shown in the film libraries.
        self._fill_row(WATCH_LATER_ROW, lambda: [] if is_tv else watch_later.items(self.client))
        self._fill_row(RECENTLY_ADDED_ROW, lambda: self.client.get_latest_items(library_id))
        if not keep_random:
            self._fill_row(RANDOM_ROW, lambda: self.client.get_random_items(library_id, item_type))

    def _fill_row(self, row_id, fetch, make_item=None):
        """Fill a row with what fetch() returns. make_item turns each into a ListItem
        (media_item unless given)."""
        make_item = make_item or (lambda item: media_item(self.client, item))
        try:
            items = fetch()
        except JellyfinError as error:
            log(f"Couldn't load row {row_id}: {error}", xbmc.LOGWARNING)
            items = []

        self._row_data[row_id] = {item["Id"]: item for item in items}
        row = self.getControl(row_id)
        # Add the new items before taking the old ones out. Emptied, even for a moment, a row
        # hides itself; the stack of rows then shifts, and Kodi doesn't always scroll it back to
        # the focused row, which leaves the row above showing in its place.
        old_count = row.size()
        row.addItems([make_item(item) for item in items])
        for _ in range(old_count):
            row.removeItem(0)

    def _recent_channels(self):
        """The channels watched most recently, newest first, with what's on them now."""
        ids = recent_channels.channel_ids()
        if not ids:
            return []
        channels = {channel["Id"]: channel for channel in self.client.get_channels()}
        # A channel no longer on the server just drops out of the row.
        return [channels[channel_id] for channel_id in ids if channel_id in channels]

    def _channel_card(self, channel):
        return channel_card_item(self.client, channel, datetime.now(timezone.utc))

    def _open_selected_library(self):
        selected = self._selected_library()
        if selected is None:
            return
        collection_type = selected.get("CollectionType", "")
        if collection_type == LIVE_TV:
            show_live_tv(self.client)
            self._refresh_rows()
            return
        item_type = LIBRARY_ITEM_TYPES[collection_type]
        show_library(self.client, selected["Id"], selected.get("Name", ""), item_type)
        self._refresh_rows()

    # Spotlight --------------------------------------------------------------------

    def _load_spotlight(self, library_id, item_type):
        self._spot_source = (library_id, item_type)
        try:
            self._spotlight = self.client.get_spotlight_items(library_id, item_type, SPOTLIGHT_TITLES)
        except JellyfinError as error:
            log(f"Couldn't load the spotlight: {error}", xbmc.LOGWARNING)
            self._spotlight = []
        self._spot_index = 0
        self._spot_shown_at = time.monotonic()

    def _cycle_spotlight(self):
        """Background thread: while the library bar has focus and nothing covers this screen,
        move the spotlight on to the next title every SPOTLIGHT_SECONDS."""
        monitor = xbmc.Monitor()
        seconds = 0
        while self._open and not monitor.waitForAbort(1):
            seconds += 1
            if seconds % WEATHER_CHECK_SECONDS == 0:
                # The weather arrives a while after startup: pick up its icon without waiting
                # for a key press.
                icon = weather.icon()
                if icon != self.getProperty("weather_icon"):
                    self.setProperty("weather_icon", icon)
            if not self._spotlight_may_change():
                continue
            if time.monotonic() - self._spot_shown_at < SPOTLIGHT_SECONDS or len(self._spotlight) < 2:
                continue
            # Fade out, change, fade back in; unless focus moved meanwhile.
            self.setProperty("spot_changing", "true")
            try:
                monitor.waitForAbort(SPOTLIGHT_FADE_SECONDS)
                if self._spotlight_may_change() and self._spotlight:
                    self._spot_index = (self._spot_index + 1) % len(self._spotlight)
                    if self._spot_index == 0:
                        self._refill_spotlight()
                    self._update_spotlight()
            finally:
                self.setProperty("spot_changing", "")
                self._spot_shown_at = time.monotonic()

    def _refill_spotlight(self):
        """Once the spotlight has shown all its titles, a fresh random few from the same
        library, so it doesn't go round the same ones."""
        source = self._spot_source
        if source is None:
            return
        try:
            titles = self.client.get_spotlight_items(*source, SPOTLIGHT_TITLES)
        except JellyfinError as error:
            log(f"Couldn't load more spotlight titles: {error}", xbmc.LOGWARNING)
            return
        if titles and self._spot_source == source:
            self._spotlight = titles

    def _spotlight_may_change(self):
        """The spotlight moves on by itself only while the top bar or its own buttons have focus,
        and nothing covers this screen."""
        if not self._open or self._covered:
            return False
        focus = self.getFocusId()
        return self._bar.owns(focus) or focus in SPOTLIGHT_BUTTON_IDS

    def _update_spotlight(self, row_id=None, position=None):
        """Show the focused poster's details. With no row given (the library bar has focus),
        the spotlight's current title, or else the first poster of the first row with any.

        position names the poster outright, for just after selectItem(), which Kodi applies
        a moment later.

        With no row given, the spotlight is in button mode: Play and More info show in place
        of the badges, which come back once a poster has focus.
        """
        self.setProperty("spot_buttons", "true" if row_id is None else "")
        cycling = row_id is None and self._spotlight
        self._show_dots(self._spot_index % len(self._spotlight) if cycling else None)
        if cycling:
            self._show_spotlight_data(self._spotlight[self._spot_index % len(self._spotlight)])
            return
        rows = (row_id,) if row_id else ROWS
        data = None
        for row in rows:
            control = self.getControl(row)
            selected = control.getListItem(position) if position is not None else control.getSelectedItem()
            if selected is not None:
                data = self._row_data[row].get(selected.getProperty("id"))
                break

        self._show_spotlight_data(data or {})

    def _show_dots(self, current):
        """The position dots under the buttons: which of the spotlight's titles is showing.
        None clears them."""
        count = len(self._spotlight) if current is not None and len(self._spotlight) > 1 else 0
        for number in range(1, SPOTLIGHT_TITLES + 1):
            if number > count:
                state = ""
            else:
                state = "current" if number - 1 == current else "other"
            self.setProperty(f"spot_dot_{number}", state)

    def _show_spotlight_data(self, data):
        self._spot_data = data
        self.setProperty("spot_play_label", _play_label(data))
        self.setProperty("spot_info", "true" if data and data.get("Type") != CHANNEL_TYPE else "")
        if data.get("Type") == CHANNEL_TYPE:
            self._show_channel_spotlight(data)
            return
        is_episode = data.get("Type") == "Episode"
        title = data.get("SeriesName", "") if is_episode else data.get("Name", "")
        episode = (episode_line(data), data.get("Name", "")) if is_episode else ()
        details = (spotlight_meta(data), ends_at_text(data, datetime.now(timezone.utc)))
        self.setProperty("spot_title", title.upper())
        self.setProperty("spot_logo", (logo_url(self.client, data) if data else None) or "")
        self.setProperty("spot_episode", "  ·  ".join(part for part in episode if part))
        self.setProperty("spot_meta", "  ·  ".join(part for part in details if part))
        self.setProperty("spot_plot", data.get("Overview", ""))
        self.setProperty("spot_backdrop", (backdrop_url(self.client, data) if data else None) or "")

        # Resolution and audio: for something played in one go, asked for once focus rests.
        self._spot_id = data.get("Id")
        if data.get("Type") in PLAYABLE_TYPES:
            media_details.show(self, "spot", self._media.request(data["Id"]))
        else:
            self._media.cancel()
            media_details.show(self, "spot", None)

    def _move_from_spotlight_buttons(self, button, action_id):
        """Up to the top bar; Down to the rows; Left and Right between Play and More info, and
        past them to the previous or next of the spotlight's titles."""
        if action_id == xbmcgui.ACTION_MOVE_UP:
            self._move_focus(FIRST_BUTTON_ID + self._bar.selected_index)
        elif action_id == xbmcgui.ACTION_MOVE_DOWN:
            # To the first row with posters, named outright: Kodi applies setFocusId a moment
            # later, so asking it what has focus straight after would still say the button.
            row = next((row for row in ROWS if self.getControl(row).size()), None)
            if row is not None:
                self._move_focus(row)
                self._update_spotlight(row)
        elif action_id == xbmcgui.ACTION_MOVE_LEFT:
            if button == INFO_BUTTON and self.getProperty("spot_play_label"):
                self._move_focus(PLAY_BUTTON)
            else:
                self._step_spotlight(-1)
        elif button == PLAY_BUTTON and self.getProperty("spot_info"):
            self._move_focus(INFO_BUTTON)
        else:
            self._step_spotlight(1)

    def _step_spotlight(self, step):
        """Show the spotlight's previous (-1) or next (1) title, with focus on Play."""
        if len(self._spotlight) < 2:
            return
        self._spot_index = (self._spot_index + step) % len(self._spotlight)
        self._update_spotlight()
        self._move_focus(PLAY_BUTTON)
        self._spot_shown_at = time.monotonic()

    def _use_spotlight(self, button):
        """Play (or watch) what the spotlight shows, or open its info screen. Afterwards the
        rows are refreshed and focus comes back to the button."""
        data = self._spot_data or {}
        if not data.get("Id"):
            return
        is_season = data.get("Type") == SEASON_TYPE
        if button == INFO_BUTTON:
            if is_season:
                self._open_season(data)
            else:
                show_details(self.client, data["Id"])
        elif data.get("Type") == CHANNEL_TYPE:
            show_live_tv(self.client, channel_id=data["Id"])
        elif data.get("Type") == "Series" or is_season:
            # A show, or a season of one: the show's next episode to watch.
            series_id = data.get("SeriesId") if is_season else data["Id"]
            try:
                episode = self.client.get_next_up(series_id) or self.client.get_first_episode(series_id)
            except JellyfinError as error:
                log(f"Couldn't find an episode to play: {error}", xbmc.LOGWARNING)
                self._notify("Couldn't find an episode to play.")
                return
            if episode:
                play(self.client, episode)
        else:
            play(self.client, data)
        shown = data
        self._refresh_rows()
        # Keep what was just used in the spotlight, rather than moving on from it.
        self._show_spotlight_data(shown)
        self.setFocusId(button)

    def _show_channel_spotlight(self, channel):
        """A recent channel: its logo, the programme on now and how far it has got."""
        program = channel.get("CurrentProgram") or {}
        title = program.get("Name") or channel.get("Name", "")
        episode = (title, program.get("EpisodeTitle", ""))
        self.setProperty("spot_title", title.upper())
        self.setProperty("spot_logo", channel_logo_url(self.client, channel) or "")
        self.setProperty("spot_episode", "  ·  ".join(part for part in episode if part))
        self.setProperty("spot_meta", programme_meta(channel, datetime.now(timezone.utc)))
        self.setProperty("spot_plot", program.get("Overview", ""))
        self.setProperty("spot_backdrop", program_image_url(self.client, program, PROGRAM_BACKDROP_WIDTH) or "")
        self._spot_id = channel.get("Id")
        self._media.cancel()
        media_details.show(self, "spot", None)

    def _show_media_info(self, item_id, info):
        if item_id == self._spot_id:
            media_details.show(self, "spot", info)

    # Details --------------------------------------------------------------------

    def _open_selected_item(self, row_id):
        selected = self.getControl(row_id).getSelectedItem()
        if selected is None:
            return
        item_id = selected.getProperty("id")
        position = self.getControl(row_id).getSelectedPosition()
        if row_id == RECENT_CHANNELS_ROW:
            # Straight to watching; back out of the guide returns here, to the same channel,
            # now first in the row.
            show_live_tv(self.client, channel_id=item_id)
            self._refresh_rows(focus_row=row_id, item_id=item_id, position=position)
            return
        data = self._row_data[row_id].get(item_id) or {}
        if data.get("Type") == SEASON_TYPE:
            self._open_season(data)
        else:
            show_details(self.client, item_id)
        self._refresh_rows(focus_row=row_id, item_id=item_id, position=position)

    def _open_season(self, season):
        """A season (Recently Added lists one when new episodes arrive in it): straight to its
        episodes. It has no detail page of its own, and nothing to play by itself."""
        # Imported here: the episodes screen opens detail pages, which import this module's peers.
        from resources.lib.episodes import show_episodes

        try:
            series = self.client.get_item(season["SeriesId"])
        except (JellyfinError, KeyError) as error:
            log(f"Couldn't open the show of season {season.get('Id')}: {error}", xbmc.LOGWARNING)
            self._notify("Couldn't open this season.")
            return
        show_episodes(self.client, series, season["Id"])

    def _refresh_rows(self, focus_row=None, item_id=None, position=0):
        """Reload the rows so progress and watched items are up to date, keeping the place.

        With focus_row, focus returns to item_id in that row; if it has gone from the row
        (finished, so no longer in Continue Watching), to the poster now in its old position.
        The Random row isn't reshuffled, so what was just opened is still there.
        """
        library = self._selected_library()
        if library is not None:
            self._load_rows(library, keep_random=True)

        row = self.getControl(focus_row) if focus_row else None
        if row is None or not row.size():
            self._bar.focus()
            self._update_spotlight()
            return

        ids = [row.getListItem(index).getProperty("id") for index in range(row.size())]
        index = ids.index(item_id) if item_id in ids else min(position, row.size() - 1)
        row.selectItem(index)
        self.setFocusId(focus_row)
        self._update_spotlight(focus_row, index)

    # Back --------------------------------------------------------------------------

    def _go_back(self):
        """Step back one stage: to the start of a row, up to the library bar, to the first
        library, then to Settings.

        Only after that does Back leave JellyELEC, and never in appliance mode, where there's
        nothing behind it (Settings has Exit to Kodi for that).
        """
        focus = self.getFocusId()
        if focus in (SOMETHING_BUTTON, SEARCH_BUTTON, PLAY_BUTTON, INFO_BUTTON):
            self._bar.focus()
            self._update_spotlight()
            return
        if focus in ROWS:
            row = self.getControl(focus)
            if row.getSelectedPosition() > 0:
                row.selectItem(0)
                self._update_spotlight(focus, 0)
            else:
                self._leave_rows_for_library_bar()
            return

        if self._bar.owns(focus) and self._bar.selected_index > 0:
            self._bar.select(0)
            self._bar.focus()
            self._show_selected_library()
            return
        if self._bar.owns(focus):
            # From the first library, Back goes on to Settings.
            self.setFocusId(SETTINGS_BUTTON)
            return

        if not appliance.is_enabled():
            self.close()

    def _leave_rows_for_library_bar(self):
        """Go up to the library bar, so that Down comes back to the first row, not this one.

        The stack of rows remembers its last focused row; focusing the first row on the way
        up makes that the one it remembers.
        """
        first_row = next((row for row in ROWS if self.getControl(row).size()), None)
        if first_row is not None:
            self.setFocusId(first_row)
        self._bar.focus()
        self._update_spotlight()

    # Settings and signing out ----------------------------------------------------

    def _open_settings(self):
        next_step = show_settings(self.connection)
        if next_step == SIGN_OUT:
            self._sign_out()
        elif next_step:
            self.next_step = next_step
            self.close()

    def _sign_out(self):
        self.connection.sign_out()
        storage.save(self.connection)
        self.next_step = SIGN_OUT
        self.close()

    # Helpers --------------------------------------------------------------------

    @staticmethod
    def _notify(message):
        xbmcgui.Dialog().notification(ADDON_NAME, message, xbmcgui.NOTIFICATION_WARNING)


def _play_label(data):
    """The spotlight's play button: Resume for something part-watched, Watch for a channel,
    Play otherwise; empty when the spotlight is empty."""
    if not data or not data.get("Id"):
        return ""
    if data.get("Type") == CHANNEL_TYPE:
        return "Watch"
    if (data.get("UserData") or {}).get("PlaybackPositionTicks"):
        return "Resume"
    return "Play"
