"""The episodes screen: the show's seasons along the top, that season's episodes below, and
the focused episode's details on the right (heading, Ends at, resolution and audio, plot).

OK on an episode opens its detail page. Back from the episodes goes up to the seasons; Back
from the seasons closes the screen.
"""

from datetime import datetime, timezone

import xbmc
import xbmcgui

from resources.lib import go_home, media_details
from resources.lib.api import JellyfinError
from resources.lib.detail import show_details
from resources.lib.formatting import ends_at_text, episode_heading, spotlight_meta
from resources.lib.kodi import ADDON_NAME, log, screen
from resources.lib.listitems import backdrop_url, episode_item, logo_url

# Control IDs, matching jellyelec-episodes.xml.
SEASON_BAR = 600
EPISODE_LIST = 610

CLOSE_ACTIONS = (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU)


def show_episodes(client, series, season_id):
    """Open the episodes screen for a show, starting on one season. Returns when the user goes back."""
    layout = screen("jellyelec-episodes.xml")
    if layout[0].startswith("htblack-"):
        from resources.lib.ht_episodes import HTBlackEpisodesWindow as window_class  # it builds on this module
    else:
        window_class = EpisodesWindow
    window = window_class(*layout)
    window.client = client
    window.series = series
    window.season_id = season_id
    window.doModal()
    del window


class EpisodesWindow(xbmcgui.WindowXML):
    """Set client, series (Jellyfin data) and season_id before calling doModal()."""

    client = None
    series = None
    season_id = None

    _loaded = False
    _shown_season_id = None
    _episodes = None  # Jellyfin data for the listed episodes, keyed by item ID
    _media = None  # loads the focused episode's resolution and audio

    # Kodi events ------------------------------------------------------------------

    def onInit(self):
        if go_home.on_the_way(self):
            return
        # onInit runs again after the detail page closes; load only once.
        if self._loaded:
            return
        self._loaded = True
        self._media = media_details.MediaInfoLoader(self.client, self._show_media_info)
        self.setProperty("series_name", self.series.get("Name", ""))
        self.setProperty("logo", logo_url(self.client, self.series) or "")
        self.setProperty("backdrop", backdrop_url(self.client, self.series) or "")
        self._load_seasons()

    def onAction(self, action):
        if go_home.pressed(action):
            go_home.leave(self)
            return
        if action.getId() in CLOSE_ACTIONS:
            self._go_back()
            return
        focus = self.getFocusId()
        if focus == SEASON_BAR:
            self._show_selected_season()
        elif focus == EPISODE_LIST:
            self._update_episode_panel()

    def onClick(self, control_id):
        if control_id == EPISODE_LIST:
            self._open_selected_episode()
        elif control_id == SEASON_BAR:
            self._focus_episodes()

    def _go_back(self):
        """From the episodes, up to the seasons; from the seasons, close."""
        if self.getFocusId() == EPISODE_LIST:
            self.setFocusId(SEASON_BAR)
            return
        self._media.cancel()
        self.close()

    # Seasons ----------------------------------------------------------------------

    def _load_seasons(self):
        try:
            seasons = self.client.get_seasons(self.series["Id"])
        except JellyfinError as error:
            log(f"Couldn't load seasons of {self.series['Id']}: {error}", xbmc.LOGWARNING)
            _notify("Couldn't load the seasons.")
            return

        bar = self.getControl(SEASON_BAR)
        bar.reset()
        start_position = 0
        for position, season in enumerate(seasons):
            entry = xbmcgui.ListItem(label=season.get("Name", ""), offscreen=True)
            entry.setProperty("id", season["Id"])
            bar.addItem(entry)
            if season["Id"] == self.season_id:
                start_position = position
        if not seasons:
            return

        # Kodi applies selectItem a moment later, so don't read the selection back here:
        # load the chosen season directly.
        bar.selectItem(start_position)
        self._show_season(seasons[start_position]["Id"])
        self._focus_episodes()

    def _show_selected_season(self):
        """Load the season highlighted in the bar, unless it's already showing."""
        selected = self.getControl(SEASON_BAR).getSelectedItem()
        if selected is not None and selected.getProperty("id") != self._shown_season_id:
            self._show_season(selected.getProperty("id"))

    def _show_season(self, season_id):
        """Load one season's episodes into the list."""
        self._shown_season_id = season_id
        try:
            episodes = self.client.get_episodes(self.series["Id"], season_id)
        except JellyfinError as error:
            log(f"Couldn't load episodes of season {season_id}: {error}", xbmc.LOGWARNING)
            _notify("Couldn't load the episodes.")
            episodes = []

        self._episodes = {episode["Id"]: episode for episode in episodes}
        episode_list = self.getControl(EPISODE_LIST)
        episode_list.reset()
        episode_list.addItems([episode_item(self.client, episode) for episode in episodes])
        self._update_episode_panel(0)

    def _focus_episodes(self):
        self.setFocusId(EPISODE_LIST if self.getControl(EPISODE_LIST).size() else SEASON_BAR)

    # Episodes ---------------------------------------------------------------------

    def _update_episode_panel(self, position=None):
        """Show an episode's details on the right.

        position: which episode to show. Leave it out to use the one highlighted in the list.
        """
        episode_list = self.getControl(EPISODE_LIST)
        if position is None:
            position = episode_list.getSelectedPosition()
        selected = episode_list.getListItem(position) if 0 <= position < episode_list.size() else None

        data = (self._episodes.get(selected.getProperty("id")) if selected else None) or {}
        parts = [spotlight_meta(data), ends_at_text(data, datetime.now(timezone.utc))] if data else []
        self.setProperty("episode_heading", episode_heading(data) if data else "")
        self.setProperty("episode_meta", "  ·  ".join(part for part in parts if part))
        self.setProperty("episode_plot", data.get("Overview", ""))
        media_details.show(self, "episode", self._media.request(data["Id"]) if data else None)

    def _show_media_info(self, item_id, info):
        """The focused episode's resolution and audio, once loaded (from another thread)."""
        selected = self.getControl(EPISODE_LIST).getSelectedItem()
        if selected is not None and selected.getProperty("id") == item_id:
            media_details.show(self, "episode", info)

    def _open_selected_episode(self):
        episode_list = self.getControl(EPISODE_LIST)
        selected = episode_list.getSelectedItem()
        if selected is None:
            return
        position = episode_list.getSelectedPosition()

        show_details(self.client, selected.getProperty("id"))

        # Reload so watched marks are current, then return to the same episode.
        self._show_season(self._shown_season_id)
        if episode_list.size():
            position = min(position, episode_list.size() - 1)
            episode_list.selectItem(position)
            self.setFocusId(EPISODE_LIST)
            self._update_episode_panel(position)


def _notify(message):
    xbmcgui.Dialog().notification(ADDON_NAME, message, xbmcgui.NOTIFICATION_WARNING)
