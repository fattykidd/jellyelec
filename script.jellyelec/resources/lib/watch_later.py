"""Watch later: films you've spotted (in a Cinema mode trailer, or on a film's page) and want to
remember. The list is a playlist called Watch later on the Jellyfin server, so it shows in
Jellyfin's other apps too and outlives the box; it's made the first time something is added.

A film leaves the list by itself once it's been watched, so the Watch later row stays a list of
what's still to see.
"""

import threading
import time

import xbmc

from resources.lib.api import JellyfinError
from resources.lib.kodi import log

NAME = "Watch later"

# What's on the list is kept for a while, so each film's page doesn't ask the server again.
KEEP_SECONDS = 60

_lock = threading.Lock()
_playlist = {"id": None, "user": None}
_cached = {"at": 0.0, "user": None, "entries": {}}  # item ID -> PlaylistItemId


def _playlist_id(client, create=False):
    """The Watch later playlist's ID for this user; with create, made if there isn't one."""
    if _playlist["user"] == client.user_id and _playlist["id"]:
        return _playlist["id"]
    playlist_id = client.find_playlist(NAME)
    if playlist_id is None and create:
        playlist_id = client.create_playlist(NAME)
        log(f"Made the {NAME} playlist.")
    if playlist_id:
        _playlist.update(id=playlist_id, user=client.user_id)
    return playlist_id


def items(client):
    """The films on the list still to watch, oldest first. Watched ones are taken off."""
    with _lock:
        playlist_id = _playlist_id(client)
        if not playlist_id:
            _remember(client, {})
            return []
        entries = client.get_playlist_items(playlist_id)
        watched = [entry for entry in entries if (entry.get("UserData") or {}).get("Played")]
        if watched:
            try:
                client.remove_from_playlist(playlist_id, [entry["PlaylistItemId"] for entry in watched
                                                          if entry.get("PlaylistItemId")])
                log(f"Took {len(watched)} watched film(s) off {NAME}.")
            except JellyfinError as error:
                log(f"Couldn't tidy {NAME}: {error}", xbmc.LOGWARNING)
        to_watch = [entry for entry in entries if entry not in watched]
        _remember(client, {entry["Id"]: entry.get("PlaylistItemId") for entry in to_watch})
        return to_watch


def contains(client, item_id):
    """Whether a film is on the list (from what was last seen, at most KEEP_SECONDS old)."""
    if (_cached["user"] != client.user_id or time.monotonic() - _cached["at"] > KEEP_SECONDS):
        try:
            items(client)
        except JellyfinError as error:
            log(f"Couldn't read {NAME}: {error}", xbmc.LOGWARNING)
            return False
    return item_id in _cached["entries"]


def add(client, item_id):
    """Put a film on the list. False if it was there already."""
    if contains(client, item_id):
        return False
    with _lock:
        client.add_to_playlist(_playlist_id(client, create=True), item_id)
        _cached["at"] = 0.0  # read it again next time, for the new entry's PlaylistItemId
        _cached["entries"][item_id] = None
    return True


def remove(client, item_id):
    """Take a film off the list."""
    if not contains(client, item_id):
        return
    with _lock:
        entry_id = _cached["entries"].get(item_id)
        if entry_id is None:
            _cached["at"] = 0.0
    if entry_id is None:
        items(client)
        entry_id = _cached["entries"].get(item_id)
    if entry_id:
        client.remove_from_playlist(_playlist_id(client), [entry_id])
    _cached["entries"].pop(item_id, None)


def _remember(client, entries):
    _cached.update(at=time.monotonic(), user=client.user_id, entries=entries)
