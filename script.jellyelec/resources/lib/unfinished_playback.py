"""Playback that Kodi never finished reporting.

While a film plays, what's playing and where it's up to are kept in a small file. A normal
stop removes it. If Kodi goes down mid-film, the file is still there next time JellyELEC
starts, and Jellyfin is told the playback stopped at the last known position. Otherwise the
server would show the box still playing, and keep doing so until it gives up on it.
"""

import json
import os

import xbmc

from resources.lib.api import JellyfinError
from resources.lib.kodi import PROFILE_PATH, log

PLAYING_FILE = os.path.join(PROFILE_PATH, "now_playing.json")


def note(item_id, media_source_id, play_session_id, position_ticks):
    """Keeps what's playing and where it's up to."""
    record = {
        "item": item_id,
        "source": media_source_id,
        "session": play_session_id,
        "ticks": int(position_ticks),
    }
    try:
        os.makedirs(PROFILE_PATH, exist_ok=True)
        temporary = PLAYING_FILE + ".new"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(record, file)
        os.replace(temporary, PLAYING_FILE)
    except OSError as error:
        log(f"Couldn't note what's playing: {error}", xbmc.LOGWARNING)


def clear():
    """Playback ended and was reported: nothing left to finish."""
    try:
        os.remove(PLAYING_FILE)
    except FileNotFoundError:
        pass
    except OSError as error:
        log(f"Couldn't clear what was playing: {error}", xbmc.LOGWARNING)


def finish(client):
    """Tells Jellyfin a playback left over from a crash has stopped."""
    try:
        with open(PLAYING_FILE, encoding="utf-8") as file:
            record = json.load(file)
    except FileNotFoundError:
        return
    except (OSError, ValueError) as error:
        log(f"Couldn't read what was playing: {error}", xbmc.LOGWARNING)
        clear()
        return
    try:
        client.report_playback_stopped(
            record["item"], record["source"], record["session"], record["ticks"]
        )
        log("Told the server that playback left over from the last run has stopped.")
    except (JellyfinError, KeyError, TypeError) as error:
        log(f"Couldn't finish the playback left over from the last run: {error}", xbmc.LOGWARNING)
    clear()
