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

# JellyELEC's looks: each is a folder of screens under resources/skins. HT Black has its own
# copy of the screens ported to it so far; for the rest it uses Classic's (Default).
LOOK_SETTING = "look"
CLASSIC_FOLDER = "Default"
LOOK_FOLDERS = {"Classic": CLASSIC_FOLDER, "HT Black": "HTBlack"}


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


def skin_for(xml_name):
    """The skin folder to open a screen from: the chosen look's, if it has that screen, or
    Classic's. Pass it as WindowXML's skin, with the screen's file name."""
    folder = LOOK_FOLDERS.get(xbmcaddon.Addon().getSetting(LOOK_SETTING), CLASSIC_FOLDER)
    if folder != CLASSIC_FOLDER and os.path.exists(
            os.path.join(ADDON_PATH, "resources", "skins", folder, "1080i", xml_name)):
        return folder
    return CLASSIC_FOLDER
