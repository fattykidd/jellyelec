"""Which film comes next in a movie collection, for Up Next at the end of a film.

The collection is the one the film was opened from, if it was (a collection's page notes what's
in it as it opens). Otherwise it's the collection Jellyfin made from TMDB's for the film: the
film carries TMDB's collection ID, and so does the collection. The next film is the one after
it in release order.
"""

import xbmc

from resources.lib.api import JellyfinError
from resources.lib.kodi import log

# The collections opened in this session: {collection ID: (name, [film IDs in order])}.
_opened = {}
# The order collections were opened in, newest last: a film in two is followed in the newest.
_opened_order = []
# Every collection with its TMDB ID, loaded once a session: {TMDB collection ID: (ID, name)}.
_by_tmdb_id = None


class NextFilm:
    """The film after another in a collection: item (Jellyfin data), collection (its name),
    number (the next film's place, counting from 1) and count (films in the collection)."""

    def __init__(self, item, collection, number, count):
        self.item = item
        self.collection = collection
        self.number = number
        self.count = count


def remember(collection_id, name, items):
    """A collection's page opened: note its films, so a film played from it is followed by the
    next one in it."""
    _opened[collection_id] = (name, [item["Id"] for item in items if item.get("Type") == "Movie"])
    if collection_id in _opened_order:
        _opened_order.remove(collection_id)
    _opened_order.append(collection_id)


def next_film(client, movie):
    """The film after movie in its collection, or None (no collection, or it's the last)."""
    found = _opened_collection(movie["Id"]) or _tmdb_collection(client, movie)
    if found is None:
        return None
    collection_id, name = found
    try:
        films = [item for item in client.get_collection_items(collection_id) if item.get("Type") == "Movie"]
    except JellyfinError as error:
        log(f"Couldn't load collection {name}: {error}", xbmc.LOGWARNING)
        return None
    place = next((index for index, film in enumerate(films) if film.get("Id") == movie["Id"]), None)
    if place is None or place + 1 >= len(films):
        return None
    return NextFilm(films[place + 1], name, place + 2, len(films))


def _opened_collection(movie_id):
    for collection_id in reversed(_opened_order):
        name, film_ids = _opened[collection_id]
        if movie_id in film_ids:
            return collection_id, name
    return None


def _tmdb_collection(client, movie):
    tmdb_id = (movie.get("ProviderIds") or {}).get("TmdbCollection")
    if not tmdb_id:
        return None
    global _by_tmdb_id
    if _by_tmdb_id is None:
        try:
            collections = client.get_collections()
        except JellyfinError as error:
            log(f"Couldn't list the movie collections: {error}", xbmc.LOGWARNING)
            return None
        _by_tmdb_id = {}
        for collection in collections:
            collection_tmdb_id = (collection.get("ProviderIds") or {}).get("Tmdb")
            if collection_tmdb_id:
                _by_tmdb_id[str(collection_tmdb_id)] = (collection["Id"], collection.get("Name", ""))
    return _by_tmdb_id.get(str(tmdb_id))
