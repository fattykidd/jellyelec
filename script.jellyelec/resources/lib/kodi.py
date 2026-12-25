"""Shared Kodi helpers: add-on details, logging, and which skin folder a screen comes from."""

import os

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()
ADDON_ID = ADDON.getAddonInfo("id")
ADDON_NAME = ADDON.getAddonInfo("name")
ADDON_PATH = ADDON.getAddonInfo("path")
ADDON_VERSION = ADDON.getAddonInfo("version")
PROFILE_PATH = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))

# JellyELEC's looks. Classic's screens are jellyelec-<name>.xml; HT Black's own versions sit
# beside them as htblack-<name>.xml, sharing the same textures. Screens HT Black hasn't got
# yet open in Classic's look.
LOOK_SETTING = "look"
CLASSIC, HT_BLACK = "Classic", "HT Black"
SKIN_FOLDER = os.path.join(ADDON_PATH, "resources", "skins", "Default", "1080i")


def device_name():
    """The box's name as set in Kodi, shown on the server's Devices page."""
    name = xbmc.getInfoLabel("System.FriendlyName") or "CoreELEC"
    return name.replace('"', "")


def setting(setting_id):
    """Read a setting fresh, so changes apply without restarting JellyELEC."""
    return xbmcaddon.Addon().getSetting(setting_id)


def notify(message):
    """A short warning pop-up in the corner of the screen."""
    xbmcgui.Dialog().notification(ADDON_NAME, message, xbmcgui.NOTIFICATION_WARNING)


def log(message, level=xbmc.LOGINFO):
    """Write a line to kodi.log, tagged with the add-on ID."""
    xbmc.log(f"[{ADDON_ID}] {message}", level)


def look():
    value = xbmcaddon.Addon().getSetting(LOOK_SETTING)
    return value if value in (CLASSIC, HT_BLACK) else CLASSIC


def screen(xml_name):
    """WindowXML's first four arguments for one of JellyELEC's screens, in the chosen look:
    HT Black's version of jellyelec-<name>.xml when it has one, else Classic's."""
    return (look_version(xml_name), ADDON_PATH, "Default", "1080i")


def look_version(xml_name):
    """The file name of a screen in the chosen look (see screen())."""
    if look() == HT_BLACK:
        ht_name = xml_name.replace("jellyelec-", "htblack-", 1)
        if os.path.exists(os.path.join(SKIN_FOLDER, ht_name)):
            return ht_name
    return xml_name
