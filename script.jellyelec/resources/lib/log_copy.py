"""Copy logs to USB: the logs someone fixing a problem needs, zipped onto a USB stick.

The zip holds Kodi's log for this session (kodi.log), the one from the session before
(kodi.old.log, which is the one that matters after a crash or restart), and the most recent
crash report, if there is one. It's named with the date and time, so copies never overwrite
each other. Everything is written to the stick before JellyELEC says it's safe to unplug.
"""

import glob
import os
import time
import zipfile

import xbmcvfs

from resources.lib import picker, popups
from resources.lib.file_browser import REMOVABLE_DRIVES
from resources.lib.kodi import ADDON_NAME, ADDON_VERSION, log

HEADING = "Copy logs to USB"
LOG_DIR = xbmcvfs.translatePath("special://logpath")
LOGS = ("kodi.log", "kodi.old.log")
# Crash reports CoreELEC writes next to the logs (kodi_crash.log, kodi_crashlog_<date>.log).
CRASH_LOGS = "kodi_crash*.log"


def copy_logs_to_usb():
    drive = _choose_drive()
    if drive is None:
        return
    name, folder = drive

    files = [os.path.join(LOG_DIR, log_name) for log_name in LOGS]
    crash = _newest_crash_log()
    if crash:
        files.append(crash)
    files = [path for path in files if os.path.isfile(path)]
    if not files:
        popups.ok(HEADING, "There are no logs to copy yet.")
        return

    log(f"Copying logs to USB ({ADDON_NAME} {ADDON_VERSION}).")  # so the log says which version
    zip_name = time.strftime("jellyelec-logs-%Y-%m-%d-%H%M.zip")
    destination = os.path.join(folder, zip_name)
    try:
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, os.path.basename(path))
        with open(destination, "rb") as written:
            os.fsync(written.fileno())
        os.sync()
    except OSError as error:
        log(f"Couldn't copy logs to {folder}: {error}", xbmc.LOGWARNING)
        popups.ok(HEADING, f"The logs couldn't be copied to {name} ({error.strerror or error}).")
        return

    log(f"Copied {len(files)} logs to {destination}.")
    popups.ok(HEADING, f"Logs copied to {name} as {zip_name}.[CR]It's safe to unplug the stick.")


def _choose_drive():
    """(name, folder) of the USB stick to copy to: the only one, or the one chosen. None if
    there isn't one, or the choice was cancelled."""
    try:
        names = sorted(os.listdir(REMOVABLE_DRIVES))
    except OSError:
        names = []
    drives = [(name, os.path.join(REMOVABLE_DRIVES, name)) for name in names
              if os.path.isdir(os.path.join(REMOVABLE_DRIVES, name))
              and os.access(os.path.join(REMOVABLE_DRIVES, name), os.W_OK)]
    if not drives:
        popups.ok(HEADING, "Plug in a USB stick, then try again.")
        return None
    if len(drives) == 1:
        return drives[0]
    index = picker.choose(HEADING, [(name, "USB stick") for name, _folder in drives])
    return None if index is None else drives[index]


def _newest_crash_log():
    found = glob.glob(os.path.join(LOG_DIR, CRASH_LOGS))
    return max(found, key=os.path.getmtime) if found else None
