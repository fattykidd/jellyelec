"""The library grid: every movie or show in one library, A to Z.

Left from the first column opens the filter menu (library_filters.py): what to show, filters
and the sort order, which the grid then reloads with.

The same screen shows a collection's movies, in release order, when a collection is opened,
and the titles with a genre, from a studio or with a person in them, when one of those is
picked on a detail page.
"""

import threading
from datetime import datetime, timedelta

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib.api import JellyfinError
from resources.lib.detail import show_details
from resources.lib.formatting import clock_text
from resources.lib.kodi import ADDON_NAME, log, screen
from resources.lib.listitems import backdrop_url, media_item, poster_url
from resources.lib import film_collections, go_home, library_filters, media_details

# Control IDs, matching jellyelec-library.xml.
POSTER_GRID = 500
# Left of the grid's first column: focusing it opens the filter menu (library_filters.py).
FILTER_EDGE = 501

CLOSE_ACTIONS = (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU)

# Add-on setting: show each movie collection once in the grid, in place of its movies.
GROUP_COLLECTIONS_SETTING = "group_collections"

# Jellyfin's item types for movies and collections.
MOVIE = "Movie"
SERIES = "Series"
COLLECTION = "BoxSet"


def show_library(client, library_id, library_name, item_type):
    """Open the grid for one library. Returns when the user goes back."""
    _show_grid(client, library_id, library_name, item_type)


def show_collection(client, collection_id, collection_name):
    """Open the grid for one collection's movies. Returns when the user goes back."""
    _show_grid(client, collection_id, collection_name, COLLECTION)


def show_titles(client, title, fetch):
    """Open the grid for any list of titles: fetch() returns them, as Jellyfin data."""
    _show_grid(client, None, title, None, fetch)


def _show_grid(client, parent_id, title, item_type, fetch=None):
    window = LibraryWindow(*screen("jellyelec-library.xml"))
    window.client = client
    window.library_id = parent_id
    window.library_name = title
    window.item_type = item_type
    window.fetch = fetch
    window.doModal()
    del window


class LibraryWindow(xbmcgui.WindowXML):
    """Set client, library_id, library_name and item_type before calling doModal().

    For a collection, library_id is the collection's ID and item_type is COLLECTION.
    For any other list of titles, set fetch instead: it's called to get them.
    """

    client = None
    library_id = None
    library_name = ""
    item_type = None
    fetch = None

    _loaded = False
    _filters = None  # the filter menu's choices, for a whole library's grid
    _media = None
    _closing = False

    def onInit(self):
        if go_home.on_the_way(self):
            return
        # onInit runs again after the detail page closes; load only once.
        if self._loaded:
            return
        self._loaded = True
        self._media = media_details.MediaInfoLoader(self.client, self._show_media_info)
        self._filters = library_filters.for_library(self.library_id) if self._filterable() else None
        self._show_title()
        self._load()

    def onAction(self, action):
        if go_home.pressed(action):
            go_home.leave(self)
            return
        if action.getId() == xbmcgui.ACTION_MOVE_LEFT and self.getControl(POSTER_GRID).size() == 0:
            # Nothing matches the filters, so nothing has focus: Left still opens them.
            self._open_filters()
            return
        if action.getId() in CLOSE_ACTIONS:
            # Back goes to the top of the grid first, then out.
            grid = self.getControl(POSTER_GRID)
            if grid.getSelectedPosition() > 0:
                grid.selectItem(0)
                self._show_focused_details(grid.getListItem(0))
            else:
                self._closing = True
                self._media.cancel()
                self.close()
            return
        self._show_focused_details()

    def onFocus(self, control_id):
        if control_id == FILTER_EDGE:
            self._open_filters()

    def _open_filters(self):
        if self._filterable():
            changed = library_filters.show_menu(self.client, self.library_id, self.item_type)
            if changed is not None:
                self._filters = changed
                self._show_title()
                self._load()
                return
        self.setFocusId(POSTER_GRID)

    def _filterable(self):
        """Only a whole library's grid has the filter menu (not a collection, or a genre's titles)."""
        return self.fetch is None and self.item_type in (MOVIE, SERIES)

    def _show_title(self):
        """The library's name, and the filter menu's choices in effect in JellyELEC's purple."""
        summary = self._filters.summary() if self._filters is not None else ""
        choices = f"[COLOR FFC88BDC]  ·  {summary}[/COLOR]" if summary else ""
        self.setProperty("library_name", self.library_name + choices)
        # HT Black's top line: "MOVIES  ·  A to Z", or the choices in effect.
        self.setProperty("library_caps", self.library_name.upper())
        self.setProperty("library_choices", summary or ("A to Z" if self._filters is not None else ""))
        self.setProperty("filters_hint", "[B]LEFT[/B]  Filters and sorting     ·     " if self._filterable() else "")

    def onClick(self, control_id):
        if control_id != POSTER_GRID:
            return
        selected = self.getControl(POSTER_GRID).getSelectedItem()
        if selected is None:
            return
        if selected.getProperty("type") == COLLECTION:
            show_collection(self.client, selected.getProperty("id"), selected.getLabel())
        else:
            show_details(self.client, selected.getProperty("id"))

    def _load(self):
        xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
        try:
            items = self._fetch_items()
        except JellyfinError as error:
            log(f"Couldn't load library {self.library_name}: {error}", xbmc.LOGWARNING)
            xbmcgui.Dialog().notification(
                ADDON_NAME, f"Couldn't load {self.library_name}.", xbmcgui.NOTIFICATION_WARNING
            )
            items = []
        finally:
            xbmc.executebuiltin("Dialog.Close(busydialognocancel)")

        collections = sum(1 for item in items if item.get("Type") == COLLECTION)
        log(f"{self.library_name}: {len(items)} items, {collections} of them collections.")

        grid = self.getControl(POSTER_GRID)
        grid.reset()
        grid.addItems([media_item(self.client, item) for item in items])
        self.setProperty("item_count", str(len(items)))
        self.setProperty("nothing_matches", "" if items or self._filters is None else "true")
        self.setFocusId(POSTER_GRID)
        if items:
            self._show_focused_details(grid.getListItem(0))
            self._fill_in_collection_artwork(items)

    def _fetch_items(self):
        if self.fetch is not None:
            return self.fetch()
        if self.item_type == COLLECTION:
            items = self.client.get_collection_items(self.library_id)
            film_collections.remember(self.library_id, self.library_name, items)  # for Up Next
            return items
        filters = self._filters or library_filters.Filters()
        sort_by, order = filters.sort_by()
        if filters.show == library_filters.COLLECTIONS:
            return self.client.get_collection_list(filters.query(), sort_by, order)
        # Collections stand in for their movies only in the plain A to Z list: filtered or
        # sorted otherwise, every movie shows for itself.
        group = (self.item_type == MOVIE and filters.is_default()
                 and xbmcaddon.Addon().getSettingBool(GROUP_COLLECTIONS_SETTING))
        return self.client.get_library_items(self.library_id, self.item_type, group_collections=group,
                                             query=filters.query(), sort_by=sort_by, sort_order=order)

    # The focused title's details ---------------------------------------------------

    def _show_focused_details(self, item=None):
        """Ends at, now, and the resolution and audio once focus rests (from the server)."""
        item = item or self.getControl(POSTER_GRID).getSelectedItem()
        if item is None:
            return
        remaining = item.getProperty("remaining_seconds")
        ends = ""
        if remaining and int(remaining) > 0:
            ends = f"Ends at {clock_text(datetime.now().astimezone() + timedelta(seconds=int(remaining)))}"
        self.setProperty("focused_ends", ends)

        if not remaining:  # a show or collection: no single file to describe
            self._media.cancel()
            media_details.show(self, "focused", None)
            return
        media_details.show(self, "focused", self._media.request(item.getProperty("id")))

    def _show_media_info(self, item_id, info):
        selected = self.getControl(POSTER_GRID).getSelectedItem()
        if selected is not None and selected.getProperty("id") == item_id:
            media_details.show(self, "focused", info)

    # Collection artwork -------------------------------------------------------------

    def _fill_in_collection_artwork(self, items):
        """Collections without artwork of their own borrow their first movie's poster and
        backdrop. Done in the background, as it takes a request per collection."""
        bare = [
            (index, item) for index, item in enumerate(items)
            if item.get("Type") == COLLECTION and not item.get("ImageTags", {}).get("Primary")
        ]
        if bare:
            log(f"{len(bare)} collections have no poster; borrowing their first movie's.")
            threading.Thread(target=self._borrow_artwork, args=(bare,), daemon=True).start()

    def _borrow_artwork(self, bare):
        grid = self.getControl(POSTER_GRID)
        for index, collection in bare:
            if self._closing:
                return
            try:
                movies = self.client.get_collection_items(collection["Id"])
            except JellyfinError as error:
                log(f"Couldn't look inside collection {collection.get('Name')}: {error}", xbmc.LOGWARNING)
                continue
            first = next((movie for movie in movies if poster_url(self.client, movie)), None)
            if first is None:
                continue
            art = {"poster": poster_url(self.client, first)}
            if not collection.get("BackdropImageTags"):
                art["fanart"] = backdrop_url(self.client, first)
            list_item = grid.getListItem(index)
            if list_item.getProperty("id") == collection["Id"]:
                list_item.setArt({kind: url for kind, url in art.items() if url})
                # The poster is a movie's, so the tile shows the collection's name over it.
                list_item.setProperty("borrowed_poster", "true")
