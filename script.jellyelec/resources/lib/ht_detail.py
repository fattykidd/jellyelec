"""The detail page in the HT Black look: a strip of icons down the left, the poster, and the
title's details beside it.

The icons are Play, Cinema mode, Trailer, Audio and subtitles, Watched, Favourite, Watch later
(films) and More (From start, Version, Media info and Artwork); the focused one's name shows in
a tooltip beside it.
Right from the icons brings up the rows: More of (the genres, studio and directors), then
Seasons, Cast and crew, More like this and Special features. Back goes back to the icons
(Left goes round a row, as Right does).

Loading, playing and the rows themselves are the Classic page's (detail.py): this class changes
how it's laid out and moved around.
"""

from datetime import datetime, timezone

import xbmc
import xbmcgui

from resources.lib import popups, track_choice, versions
from resources.lib.detail import (
    CAST_ROW,
    CINEMA_BUTTON,
    DIRECTOR_CHIPS,
    FAVOURITE_BUTTON,
    GENRE_CHIPS,
    PLAY_BUTTON,
    SEASONS_ROW,
    SIMILAR_ROW,
    SPECIAL_FEATURES_ROW,
    STUDIO_CHIP,
    TRACKS_BUTTON,
    TRAILER_BUTTON,
    WATCH_LATER_BUTTON,
    WATCHED_BUTTON,
    DetailWindow,
)
from resources.lib.formatting import age_rating, ends_at_text, remaining_ticks, runtime_text
from resources.lib.info_panels import show_artwork, show_media_info
from resources.lib.listitems import PLAYABLE_TYPES, poster_url

# Control IDs, matching htblack-detail.xml (the rest are detail.py's).
MORE_BUTTON = 340
TOOLTIP = 350

# The icons, top to bottom, and the property that hides each when it's empty (None: always shown).
ICONS = (
    (PLAY_BUTTON, "play_label"),
    (CINEMA_BUTTON, "cinema_label"),
    (TRAILER_BUTTON, "trailer_label"),
    (TRACKS_BUTTON, "tracks_label"),
    (WATCHED_BUTTON, None),
    (FAVOURITE_BUTTON, None),
    (WATCH_LATER_BUTTON, "later_shown"),
    (MORE_BUTTON, None),
)
ICON_IDS = tuple(control_id for control_id, _ in ICONS)
CHIPS = (*GENRE_CHIPS, STUDIO_CHIP, *DIRECTOR_CHIPS)
ROWS_IN_ORDER = (SEASONS_ROW, CAST_ROW, SIMILAR_ROW, SPECIAL_FEATURES_ROW)

# Where the icons sit (as in htblack-detail.xml), for placing the tooltip beside the focused one.
ICON_TOP = 70
ICON_STEP = 64 + 18
TOOLTIP_LEFT = 104

# Moving focus: how many times to try, and how long to wait each time for Kodi to do it.
FOCUS_TRIES = 10
FOCUS_WAIT_MS = 30

# How many actors the Cast line names.
CAST_NAMES = 8


class HTBlackDetailWindow(DetailWindow):
    """As DetailWindow: set client and item_id before calling doModal()."""

    # Kodi events ------------------------------------------------------------------

    def onAction(self, action):
        if action.getId() == xbmcgui.ACTION_MOVE_RIGHT and self.getFocusId() in ICON_IDS:
            self._show_rows()
            return
        super().onAction(action)

    def onFocus(self, control_id):
        # Focus changes come here whichever way they happen (Kodi's own moves, Back, setFocusId),
        # so this is what keeps the view in step with where focus is.
        self._show_view(control_id)

    def onClick(self, control_id):
        if control_id == MORE_BUTTON:
            self._show_more()
            return
        super().onClick(control_id)
        if control_id in ROWS_IN_ORDER or control_id in CHIPS:
            # Back from a person card, another title or a season: Kodi puts focus on the icons
            # (the page's default) when it comes back, so return it to the card picked. The
            # row still has that card selected.
            self._move_focus(control_id)
        elif control_id in (WATCHED_BUTTON, FAVOURITE_BUTTON, WATCH_LATER_BUTTON):
            self._show_tips()
        elif control_id == TRACKS_BUTTON:
            self._show_item()  # the Audio and Subtitles lines show what was picked

    def _go_back(self):
        if self.getFocusId() in CHIPS:
            self._focus_buttons()
            return
        super()._go_back()

    def _focus_buttons(self):
        """As Classic's (Play, or Watched when there's nothing to play), making sure focus lands."""
        self._move_focus(PLAY_BUTTON if self.getProperty("play_label") else WATCHED_BUTTON)

    # Moving between the icons and the rows -------------------------------------------

    def _show_rows(self):
        """Right from the icons: the first chip, or the first row with anything in it."""
        target = next((chip for chip in CHIPS if chip in (self._chips or {})), None)
        if target is None:
            target = next((row for row in ROWS_IN_ORDER if self.getControl(row).size()), None)
        if target is not None:
            self._move_focus(target)

    def _move_focus(self, control_id):
        """setFocusId, checked: Kodi carries it out a moment later, and can pass it over while
        the screen is switching between the details and the rows, so it's tried again until
        focus is there."""
        for _ in range(FOCUS_TRIES):
            self.setFocusId(control_id)
            xbmc.sleep(FOCUS_WAIT_MS)
            if self.getFocusId() == control_id:
                break
        self._show_view(self.getFocusId())

    def _show_view(self, focus):
        """The details while the icons have focus, the rows otherwise; and the tooltip."""
        on_icons = focus in ICON_IDS
        self.setProperty("view", "info" if on_icons else "rows")
        if on_icons:
            self._place_tooltip(focus)

    def _place_tooltip(self, focus):
        """The focused icon's name, beside it. Hidden icons leave no gap, so count the shown ones."""
        shown = [control_id for control_id, prop in ICONS if prop is None or self.getProperty(prop)]
        if focus not in shown:
            return
        tips = {
            PLAY_BUTTON: self.getProperty("play_label"),
            CINEMA_BUTTON: "Cinema mode",
            TRAILER_BUTTON: "Trailer",
            TRACKS_BUTTON: self.getProperty("tracks_label"),
            WATCHED_BUTTON: self.getProperty("watched_tip"),
            FAVOURITE_BUTTON: self.getProperty("favourite_tip"),
            WATCH_LATER_BUTTON: self.getProperty("later_tip"),
            MORE_BUTTON: "More",
        }
        self.setProperty("tip", tips[focus])
        self.getControl(TOOLTIP).setPosition(TOOLTIP_LEFT, ICON_TOP + shown.index(focus) * ICON_STEP + 10)

    # The details ------------------------------------------------------------------

    def _show_item(self):
        super()._show_item()
        item = self._item
        self.setProperty("poster", poster_url(self.client, item) or "")
        genres = [genre.get("Name", "") for genre in item.get("GenreItems") or []]
        kicker = self.getProperty("episode") if item.get("Type") == "Episode" else " / ".join(genres[:3])
        self.setProperty("kicker", kicker.upper())
        self.setProperty("year", str(item.get("ProductionYear") or ""))
        rating = [age_rating(item["OfficialRating"])] if item.get("OfficialRating") else []
        if item.get("CommunityRating"):
            rating.append(f"★ {item['CommunityRating']:.1f}")
        self.setProperty("rating", "  ·  ".join(rating))
        self._show_meta()  # again, now the year is known: the rows view's line has it

        people = item.get("People") or []
        self.setProperty("directors", ", ".join(_names(people, ("Director",))))
        self.setProperty("writers", ", ".join(_names(people, ("Writer",))))
        self.setProperty("cast", "  /  ".join(_names(people, ("Actor", "GuestStar"), CAST_NAMES)))

        source = versions.chosen_source(item)
        has_file = item.get("Type") != "Series" and source is not None
        self.setProperty("audio", track_choice.playing_name(self.item_id, source, track_choice.AUDIO)
                         if has_file else "")
        self.setProperty("subtitles", track_choice.playing_name(self.item_id, source, track_choice.SUBTITLE)
                         if has_file else "")

    def _show_meta(self):
        """Runtime (or time left) · Ends at · studio, under the genres."""
        super()._show_meta()
        item = self._item
        if item is None:
            return
        parts = []
        remaining = remaining_ticks(item)
        if remaining and remaining < (item.get("RunTimeTicks") or 0):
            parts.append(f"{runtime_text(remaining)} left")
        elif item.get("RunTimeTicks"):
            parts.append(runtime_text(item["RunTimeTicks"]))
        if item.get("Type") in PLAYABLE_TYPES:
            parts.append(ends_at_text(item, datetime.now(timezone.utc)))
        studios = item.get("Studios") or []
        if studios and studios[0].get("Name"):
            parts.append(studios[0]["Name"])
        self.setProperty("ht_meta", "  ·  ".join(part for part in parts if part))
        runtime = runtime_text(item["RunTimeTicks"]) if item.get("RunTimeTicks") else ""
        self.setProperty("rows_meta", "  ·  ".join(part for part in (self.getProperty("year"), runtime) if part))

    def _show_buttons(self):
        super()._show_buttons()
        self._show_tips()

    def _show_tips(self):
        watched = self.getControl(WATCHED_BUTTON).isSelected()
        favourite = self.getControl(FAVOURITE_BUTTON).isSelected()
        self.setProperty("watched_tip", "Mark as not watched" if watched else "Mark as watched")
        self.setProperty("favourite_tip", "Remove from favourites" if favourite else "Add to favourites")
        if self.getProperty("later_shown"):
            later = self.getControl(WATCH_LATER_BUTTON).isSelected()
            self.setProperty("later_tip", "Take off Watch later" if later else "Watch later")
        focus = self.getFocusId()
        if focus in ICON_IDS:
            self._place_tooltip(focus)

    # More -------------------------------------------------------------------------

    def _show_more(self):
        """From start, Version, Media info and Artwork: the Classic page's other buttons."""
        options = []
        if self.getProperty("from_start_label"):
            options.append(("From start", lambda: self._play(from_start=True)))
        if self.getProperty("version_label"):
            options.append((self.getProperty("version_label"), self._choose_version))
        if self.getProperty("media_info_label"):
            options.append(("Media info", lambda: show_media_info(self._item, versions.chosen_source(self._item))))
        options.append(("Artwork", lambda: show_artwork(self.client, self._item)))
        choice = popups.select("More", [label for label, _ in options])
        if choice >= 0:
            options[choice][1]()


def _names(people, kinds, limit=3):
    """The first few names of the given kinds (Director, Writer, Actor), each once."""
    found = []
    for person in people:
        name = person.get("Name")
        if person.get("Type") in kinds and name and name not in found:
            found.append(name)
    return found[:limit]
