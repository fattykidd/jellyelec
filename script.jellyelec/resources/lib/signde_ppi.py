"""signde PPI (script.signde.tinyppi): installing it and opening its settings from JellyELEC.

signde PPI shows codec and format logos for what's playing: in its own player process info
overlay, which the OSD's Player info button opens when it's installed (tools/osd_xml.py), and,
if chosen in Settings, in place of JellyELEC's badge card when playback starts (start_card.py).

It comes from signde's own Kodi repository. Installing it here takes the same steps as by hand:
the newest repository zip listed on its page goes in (zip_install.py), then Kodi installs the
add-on from that repository (kodi_addons.py; Kodi asks to confirm). From then on, Kodi keeps it
up to date like any other add-on (Settings, Update add-ons).
"""

import os
import re
import urllib.request

import xbmc
import xbmcvfs

from resources.lib import kodi_addons, popups, zip_install
from resources.lib.kodi import ADDON_VERSION, log

ADDON_ID = "script.signde.tinyppi"
NAME = "signde PPI"
REPOSITORY_ID = "repository.signde"
REPOSITORY_PAGE = "https://signde.github.io/repository.signde/"
REPOSITORY_ZIP = re.compile(r"repository\.signde-(\d+(?:\.\d+)*)\.zip")
REQUEST_TIMEOUT_SECONDS = 30


class SigndeError(Exception):
    """Installing didn't work. The message says why, in words for the screen."""


def is_installed():
    return kodi_addons.is_installed(ADDON_ID) and kodi_addons.is_enabled(ADDON_ID)


def summary():
    """For Settings: Installed or Not installed."""
    return "Installed" if is_installed() else "Not installed"


def open_or_install():
    """The Settings row: open signde PPI's own settings, or offer to install it."""
    if is_installed():
        xbmc.executebuiltin(f"Addon.OpenSettings({ADDON_ID})")
        return
    if not popups.yesno(NAME, "Install signde PPI from signde's Kodi repository? It shows codec "
                              "and format logos for what's playing, and its own player info."):
        return

    progress = popups.Progress(cancellable=False)
    progress.create(NAME, "Adding signde's repository…")
    try:
        _install_repository()
        progress.update(50, "Installing signde PPI…")
        installed = kodi_addons.install(ADDON_ID)
    except SigndeError as error:
        log(f"Couldn't install {NAME}: {error}", xbmc.LOGWARNING)
        progress.close()
        popups.ok(NAME, str(error))
        return
    progress.close()

    if installed:
        popups.ok(NAME, "signde PPI is installed. Player info on the OSD now opens it, and "
                        "Media badges when playback starts can use its logos. Press this row "
                        "again for its settings.")
    else:
        popups.ok(NAME, "signde PPI wasn't installed. If Kodi asked and you said no, press "
                        "this row to try again.")


def _install_repository():
    """Install signde's repository add-on, the newest zip on its page, if it isn't already."""
    if kodi_addons.is_installed(REPOSITORY_ID):
        kodi_addons.enable(REPOSITORY_ID)
        return
    try:
        with urllib.request.urlopen(_request(REPOSITORY_PAGE), timeout=REQUEST_TIMEOUT_SECONDS) as response:
            page = response.read().decode("utf-8", "replace")
    except OSError as error:
        raise SigndeError(f"Couldn't reach signde's repository ({error}). "
                          "Check the box's internet connection.") from error

    versions = {match.group(1) for match in REPOSITORY_ZIP.finditer(page)}
    if not versions:
        raise SigndeError("Couldn't find signde's repository on its page. It may have moved.")
    newest = max(versions, key=lambda version: [int(part) for part in version.split(".")])
    name = f"{REPOSITORY_ID}-{newest}.zip"

    path = os.path.join(xbmcvfs.translatePath("special://temp"), name)
    try:
        with urllib.request.urlopen(_request(REPOSITORY_PAGE + name), timeout=REQUEST_TIMEOUT_SECONDS) as response, \
                open(path, "wb") as file:
            file.write(response.read())
        info = zip_install.read_addon(path)
        if info.id != REPOSITORY_ID:
            raise SigndeError("The file on signde's page isn't his repository.")
        zip_install.install(path, info)
    except OSError as error:
        raise SigndeError(f"Couldn't download signde's repository ({error}).") from error
    except zip_install.ZipAddonError as error:
        raise SigndeError(str(error)) from error
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    log(f"Installed {REPOSITORY_ID} {newest}.")


def _request(url):
    return urllib.request.Request(url, headers={"User-Agent": f"JellyELEC/{ADDON_VERSION}"})
