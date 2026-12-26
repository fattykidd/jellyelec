"""A show's seasons and episodes in the HT Black look (mockups 8a and 8b).

Down the left: the show's name, its years, rating and number of seasons, its plot, and the
seasons, as the home screen's menu. Beside them, the chosen season's episodes, each with its
picture, number and name, length and how far you've got; the focused one opens out with its
plot and Ends at.

Up and Down move through the seasons, Right moves to the episodes, and Left or Back goes back to
the seasons. OK opens an episode's page; Play plays it. Back from the seasons closes the screen.

Loading the seasons and episodes is the Classic screen's (episodes.py): this class changes how
it's laid out and moved around.
"""

import xbmcgui

from resources.lib.episodes import EPISODE_LIST, SEASON_BAR, EpisodesWindow
from resources.lib.formatting import age_rating

# Play on the remote, whichever action the key map sends it as.
PLAY_ACTIONS = (xbmcgui.ACTION_PLAYER_PLAY, getattr(xbmcgui, "ACTION_PLAYER_PLAYPAUSE", 229))


class HTBlackEpisodesWindow(EpisodesWindow):
    """As EpisodesWindow: set client, series and season_id before calling doModal()."""

    def onInit(self):
        if not self._loaded:
            self._show_series()
        super().onInit()

    def onAction(self, action):
        if action.getId() in PLAY_ACTIONS and self.getFocusId() == EPISODE_LIST:
            self._play_selected_episode()
            return
        super().onAction(action)

    # The show, down the left -------------------------------------------------------

    def _show_series(self):
        series = self.series or {}
        self.setProperty("series_caps", series.get("Name", "").upper())
        self.setProperty("series_plot", series.get("Overview", ""))
        parts = [_years(series)]
        if series.get("OfficialRating"):
            parts.append(age_rating(series["OfficialRating"]))
        if series.get("CommunityRating"):
            parts.append(f"★ {series['CommunityRating']:.1f}")
        self.setProperty("series_meta", "  ·  ".join(part for part in parts if part))

    def _load_seasons(self):
        super()._load_seasons()
        bar = self.getControl(SEASON_BAR)
        count = bar.size()
        meta = self.getProperty("series_meta")
        if count:
            seasons = f"{count} season{'s' if count != 1 else ''}"
            self.setProperty("series_meta", "  ·  ".join(part for part in (meta, seasons) if part))
        # The seasons in capitals, as the home menu's entries.
        for position in range(count):
            entry = bar.getListItem(position)
            entry.setLabel(entry.getLabel().upper())

    # The chosen season's episodes --------------------------------------------------

    def _show_season(self, season_id):
        super()._show_season(season_id)
        episodes = list(self._episodes.values())
        watched = sum(1 for episode in episodes if (episode.get("UserData") or {}).get("Played"))
        # The season by its ID: Kodi applies a new selection in the bar a moment later.
        bar = self.getControl(SEASON_BAR)
        name = next((bar.getListItem(position).getLabel().upper() for position in range(bar.size())
                     if bar.getListItem(position).getProperty("id") == season_id), "")
        total = len(episodes)
        self.setProperty("season_heading", "  ·  ".join(
            part for part in (name, f"{total} EPISODE{'S' if total != 1 else ''}" if total else "") if part))
        to_go = total - watched
        self.setProperty("season_progress", "  ·  ".join(
            part for part in (f"{watched} watched" if watched else "", f"{to_go} to go" if watched and to_go else "")
            if part))

    def _play_selected_episode(self):
        """Play on an episode: play it, then come back to it with its watched mark current."""
        from resources.lib.playback import play  # playback imports pages that import this module

        episode_list = self.getControl(EPISODE_LIST)
        selected = episode_list.getSelectedItem()
        if selected is None:
            return
        data = self._episodes.get(selected.getProperty("id"))
        if not data:
            return
        position = episode_list.getSelectedPosition()
        play(self.client, data)
        self._show_season(self._shown_season_id)
        if episode_list.size():
            position = min(position, episode_list.size() - 1)
            episode_list.selectItem(position)
            self.setFocusId(EPISODE_LIST)
            self._update_episode_panel(position)


def _years(series):
    """2015–2018 for a show that ended, 2015– for one still running, 2015 otherwise."""
    start = series.get("ProductionYear")
    if not start:
        return ""
    end = (series.get("EndDate") or "")[:4]
    if series.get("Status") == "Continuing":
        return f"{start}–"
    if end and end != str(start):
        return f"{start}–{end}"
    return str(start)
