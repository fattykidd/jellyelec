"""Restarting into a newly installed JellyELEC.

Installing a new version (from Check for updates, a zip file, or anything else) only changes
the files: the running JellyELEC carries on as it was, and Kodi keeps the skin screens it has
already loaded (the OSD, the seek bar). So after an update JellyELEC:

  1. puts the new version's skin screens into the skin, using the new version's own list of
     them (its skin_patch.py, read again from disk), and
  2. restarts Kodi (not the box: a few seconds), which loads the new screens and the new code
     together, and appliance mode opens JellyELEC again.

While JellyELEC runs, a background check notices when the version on disk is newer than the
one running and offers to restart; Settings > Power has Restart JellyELEC to do it by hand.
"""

import importlib
import os
import re
import threading

import xbmc
import xbmcgui

from resources.lib.kodi import ADDON_NAME, ADDON_PATH, ADDON_VERSION, log

# How often to look at the installed version, and how long to wait before asking again after
# "Later".
CHECK_SECONDS = 30
ASK_AGAIN_SECONDS = 30 * 60

ADDON_XML = os.path.join(ADDON_PATH, "addon.xml")
# The add-on's own version: on the <addon> element, which comes before any other version="".
ADDON_VERSION_PATTERN = re.compile(r'<addon\b[^>]*\bversion="([^"]+)"')


def restart_kodi(reason):
    """Patch the skin with the installed version's screens, then restart Kodi."""
    log(f"Restarting Kodi: {reason}.")
    try:
        # Read skin_patch.py again from disk, so a new version's new screens go in too.
        from resources.lib import skin_patch

        importlib.reload(skin_patch).patch_active_skin()
    except Exception as error:  # a failed patch shouldn't stop the restart
        log(f"Couldn't patch the skin before restarting: {error}", xbmc.LOGWARNING)
    xbmc.executebuiltin("RestartApp")


def installed_version():
    """The version in addon.xml on disk (which an update replaces), or None if unreadable."""
    try:
        with open(ADDON_XML, encoding="utf-8") as file:
            match = ADDON_VERSION_PATTERN.search(file.read())
    except OSError:
        return None
    return match.group(1) if match else None


def watch_for_updates():
    """In the background, offer to restart once a newer version has been installed. It waits
    until nothing is playing, and asks again later if the answer is Later."""
    threading.Thread(target=_watch, name="JellyELEC restart check", daemon=True).start()


def _watch():
    monitor = xbmc.Monitor()
    asked_version = None
    while not monitor.waitForAbort(CHECK_SECONDS):
        version = installed_version()
        if not version or version == ADDON_VERSION or version == asked_version:
            continue
        if xbmc.getCondVisibility("Player.HasMedia"):
            continue  # don't interrupt what's playing; ask once it's finished
        log(f"JellyELEC {version} is installed (running {ADDON_VERSION}).")
        restart = xbmcgui.Dialog().yesno(
            ADDON_NAME,
            f"JellyELEC {version} is installed. Restart now to start using it?[CR]"
            "Kodi restarts, which takes a few seconds; the box doesn't reboot.",
            nolabel="Later",
            yeslabel="Restart now",
        )
        if restart:
            restart_kodi(f"to run JellyELEC {version}")
            return
        asked_version = version
        # Ask again in a while.
        if monitor.waitForAbort(ASK_AGAIN_SECONDS):
            return
        asked_version = None
