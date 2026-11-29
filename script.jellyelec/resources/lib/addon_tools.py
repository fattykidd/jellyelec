"""Settings' add-on tools: installing an add-on from a zip file, and updating add-ons.

JellyELEC images keep Kodi's automatic add-on updates off, so the box doesn't change itself
mid-use. Update add-ons turns them on just for the moment it asks Kodi to check its
repositories, waits while Kodi installs what it finds, then turns them back off and says
what changed.
"""

import time

import xbmc
import xbmcgui

from resources.lib import jsonrpc, kodi_settings, skin_patch
from resources.lib.kodi import ADDON_NAME, log

UNKNOWN_SOURCES_SETTING = "addons.unknownsources"

# Kodi's add-on updates: 0 installs them automatically, 1 only notifies, 2 never checks.
UPDATES_SETTING = "general.addonupdates"
INSTALL_AUTOMATICALLY = 0

# Kodi fetches every repository's catalogue, then installs updates one after another. There's
# no signal when it's done, so JellyELEC waits at least MIN_WAIT, then until nothing has
# changed for QUIET_PERIOD, giving up after MAX_WAIT.
MIN_WAIT_SECONDS = 20
QUIET_PERIOD_SECONDS = 15
MAX_WAIT_SECONDS = 180
POLL_SECONDS = 2


# Install from a zip file --------------------------------------------------------------

def install_from_zip():
    """Kodi's "Install from zip file": choose a zip (from the box, a USB drive or a network
    share) and install it. Kodi only allows this with "Unknown sources" on."""
    if not _unknown_sources_allowed():
        return
    xbmc.executebuiltin("InstallFromZip")


def _unknown_sources_allowed():
    """True if Kodi accepts add-ons from zip files, after asking to allow it if needed."""
    try:
        if kodi_settings.get_value(UNKNOWN_SOURCES_SETTING):
            return True
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't read {UNKNOWN_SOURCES_SETTING}: {error}", xbmc.LOGWARNING)
        return False
    allow = xbmcgui.Dialog().yesno(
        ADDON_NAME,
        "Kodi only installs add-ons from zip files with \"Unknown sources\" allowed.[CR]"
        "Only install zips you trust: they get the same access to the box as any add-on.",
        nolabel="Cancel",
        yeslabel="Allow",
    )
    if not allow:
        return False
    try:
        kodi_settings.set_value(UNKNOWN_SOURCES_SETTING, True)
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't allow unknown sources: {error}", xbmc.LOGWARNING)
        return False
    log("Unknown sources allowed, to install from a zip file.")
    return True


# Update add-ons ---------------------------------------------------------------------

def update_addons():
    """Have Kodi check its repositories and install any add-on updates, then say what changed."""
    before = _installed_versions()
    if before is None:
        _notify("Couldn't read the installed add-ons.")
        return

    previous_setting = _updates_setting()
    _set_updates_setting(INSTALL_AUTOMATICALLY)
    log("Add-on updates: checking Kodi's repositories.")
    xbmc.executebuiltin("UpdateAddonRepos")
    try:
        after = _wait_for_updates(before)
    finally:
        if previous_setting is not None and previous_setting != INSTALL_AUTOMATICALLY:
            _set_updates_setting(previous_setting)

    updated = sorted(addon_id for addon_id, version in after.items()
                     if addon_id in before and before[addon_id] != version)
    if not updated:
        log("Add-on updates: everything was up to date.")
        xbmcgui.Dialog().ok(ADDON_NAME, "Your add-ons are up to date.")
        return

    for addon_id in updated:
        log(f"Add-on updated: {addon_id} {before[addon_id]} -> {after[addon_id]}")
    lines = [f"{_addon_name(addon_id)}  {before[addon_id]} → {after[addon_id]}" for addon_id in updated]
    message = "Updated:[CR]" + "[CR]".join(lines)
    if any(addon_id.startswith("skin.") for addon_id in updated):
        # A skin update brings back the skin's own startup and player screens; JellyELEC's go
        # back in now, and Kodi loads them at the next start.
        skin_patch.patch_active_skin()
        message += "[CR][CR]The skin was updated: restart the box to finish."
    xbmcgui.Dialog().ok(ADDON_NAME, message)


def _wait_for_updates(before):
    """Wait, with a progress dialog, while Kodi checks and installs. Returns the versions after."""
    progress = xbmcgui.DialogProgress()
    progress.create(ADDON_NAME, "Checking for add-on updates…")
    started = last_change = time.monotonic()
    current = dict(before)
    monitor = xbmc.Monitor()
    try:
        while not monitor.abortRequested() and not progress.iscanceled():
            elapsed = time.monotonic() - started
            if elapsed >= MAX_WAIT_SECONDS:
                break
            if elapsed >= MIN_WAIT_SECONDS and time.monotonic() - last_change >= QUIET_PERIOD_SECONDS:
                break
            latest = _installed_versions()
            if latest is not None and latest != current:
                current = latest
                last_change = time.monotonic()
            changed = sum(1 for addon_id, version in current.items() if before.get(addon_id) not in (None, version))
            status = f"Updated so far: {changed}" if changed else "Checking for add-on updates…"
            progress.update(min(99, int(elapsed * 100 / MAX_WAIT_SECONDS)), status)
            monitor.waitForAbort(POLL_SECONDS)
    finally:
        progress.close()
    return current


def _installed_versions():
    """{add-on ID: version} for every installed add-on, or None if Kodi didn't say."""
    try:
        addons = jsonrpc.call("Addons.GetAddons", installed=True, properties=["version"]).get("addons", [])
    except jsonrpc.JsonRpcError as error:
        log(f"Couldn't list the installed add-ons: {error}", xbmc.LOGWARNING)
        return None
    return {addon["addonid"]: addon.get("version", "") for addon in addons}


def _addon_name(addon_id):
    try:
        details = jsonrpc.call("Addons.GetAddonDetails", addonid=addon_id, properties=["name"])
        return details.get("addon", {}).get("name") or addon_id
    except jsonrpc.JsonRpcError:
        return addon_id


def _updates_setting():
    try:
        return kodi_settings.get_value(UPDATES_SETTING)
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't read {UPDATES_SETTING}: {error}", xbmc.LOGWARNING)
        return None


def _set_updates_setting(value):
    try:
        kodi_settings.set_value(UPDATES_SETTING, value)
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't set {UPDATES_SETTING}: {error}", xbmc.LOGWARNING)


def _notify(message):
    xbmcgui.Dialog().notification(ADDON_NAME, message, xbmcgui.NOTIFICATION_WARNING)
