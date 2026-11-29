"""The Live TV channels watched most recently, for Home's Recent channels row.

Kept as a list of channel IDs, newest first, in the add-on's data folder. Live TV adds a
channel once it has been watched for a little while (see live_playback.py), so flicking
past a channel doesn't put it here.
"""

import json
import os
import threading

import xbmc

from resources.lib.kodi import PROFILE_PATH, log

RECENT_CHANNELS_FILE = os.path.join(PROFILE_PATH, "recent_channels.json")
MAX_CHANNELS = 12

# Live TV's background thread writes the list while the screens may be reading it.
_lock = threading.Lock()


def channel_ids():
    """The IDs of the channels watched most recently, newest first."""
    with _lock:
        return _read()


def remember(channel_id):
    """Put a channel at the front of the list."""
    with _lock:
        ids = [channel_id] + [known for known in _read() if known != channel_id]
        try:
            os.makedirs(PROFILE_PATH, exist_ok=True)
            with open(RECENT_CHANNELS_FILE, "w", encoding="utf-8") as file:
                json.dump(ids[:MAX_CHANNELS], file)
        except OSError as error:
            log(f"Couldn't save the recent channels: {error}", xbmc.LOGWARNING)


def _read():
    try:
        with open(RECENT_CHANNELS_FILE, encoding="utf-8") as file:
            ids = json.load(file)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        log(f"Couldn't read the recent channels: {error}", xbmc.LOGWARNING)
        return []
    return [channel_id for channel_id in ids if isinstance(channel_id, str)]
