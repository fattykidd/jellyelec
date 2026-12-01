"""Installing an add-on from a zip file, without Kodi's installer.

A Kodi add-on zip holds one folder, named after the add-on, with its addon.xml inside. Reading
that tells JellyELEC what the zip is before anything is installed. Installing it:

  1. installs any add-ons it needs that the box doesn't have, from Kodi's repositories
     (kodi_addons.install; Kodi's own libraries, xbmc.*, are always there);
  2. unpacks the zip next to Kodi's add-ons and swaps it in for the old version in one step,
     putting the old one back if anything goes wrong;
  3. has Kodi pick it up (UpdateLocalAddons) and turns it on.

A new JellyELEC installed this way is noticed by the restart prompt (restart.py).
"""

import os
import re
import shutil
import xml.etree.ElementTree as ElementTree
import zipfile

import xbmc
import xbmcvfs

from resources.lib import jsonrpc, kodi_addons
from resources.lib.kodi import log

ADDONS_DIR = xbmcvfs.translatePath("special://home/addons")
ADDON_XML = re.compile(r"^([^/]+)/addon\.xml$")
# Kodi's own parts, which every add-on may name and none needs installing.
BUILT_IN_PREFIX = "xbmc."
PICK_UP_SECONDS = 15


class ZipAddonError(Exception):
    """The zip isn't an add-on Kodi could use, or installing it failed. The message says why,
    in words for the screen."""


class AddonInfo:
    """What an add-on zip holds: its ID, name, version and the add-ons it needs."""

    def __init__(self, addon_id, name, version, requires):
        self.id = addon_id
        self.name = name
        self.version = version
        self.requires = requires


def read_addon(path):
    """What's in an add-on zip. Raises ZipAddonError if it isn't one."""
    try:
        with zipfile.ZipFile(path) as archive:
            manifests = [name for name in archive.namelist() if ADDON_XML.match(name)]
            if len(manifests) != 1:
                raise ZipAddonError(
                    "This zip isn't a Kodi add-on: it has no add-on folder with an addon.xml in it."
                )
            folder = ADDON_XML.match(manifests[0]).group(1)
            root = ElementTree.fromstring(archive.read(manifests[0]))
    except (OSError, zipfile.BadZipFile) as error:
        raise ZipAddonError(f"This zip couldn't be read ({error}).") from error
    except ElementTree.ParseError as error:
        raise ZipAddonError("This add-on's addon.xml couldn't be read.") from error

    addon_id = root.get("id", "")
    if root.tag != "addon" or addon_id != folder:
        raise ZipAddonError("This zip isn't a Kodi add-on: its folder and its addon.xml don't match.")
    requires = [element.get("addon", "") for element in root.findall("./requires/import")]
    return AddonInfo(addon_id, root.get("name", addon_id), root.get("version", ""),
                     [required for required in requires if required])


def installed_version(addon_id):
    """The version of an installed add-on, or None if it isn't installed."""
    if not kodi_addons.is_installed(addon_id):
        return None
    try:
        details = jsonrpc.call("Addons.GetAddonDetails", addonid=addon_id, properties=["version"])
    except jsonrpc.JsonRpcError:
        return None
    return (details.get("addon") or {}).get("version")


def install(path, info):
    """Install the add-on in the zip at path (read_addon gave info). Raises ZipAddonError."""
    for required in info.requires:
        if required.startswith(BUILT_IN_PREFIX) or kodi_addons.is_installed(required):
            continue
        log(f"{info.id} needs {required}; installing it.")
        if not kodi_addons.install(required):
            raise ZipAddonError(
                f"{info.name} needs {required}, which couldn't be installed from Kodi's repositories."
            )

    target = os.path.join(ADDONS_DIR, info.id)
    staging = os.path.join(ADDONS_DIR, f".{info.id}.installing")
    previous = os.path.join(ADDONS_DIR, f".{info.id}.previous")
    for leftover in (staging, previous):
        shutil.rmtree(leftover, ignore_errors=True)

    try:
        _unpack(path, info.id, staging)
        if os.path.isdir(target):
            os.rename(target, previous)
        os.rename(os.path.join(staging, info.id), target)
    except (OSError, zipfile.BadZipFile) as error:
        if not os.path.isdir(target) and os.path.isdir(previous):
            os.rename(previous, target)  # put the old version back
        raise ZipAddonError(f"{info.name} couldn't be installed ({error}).") from error
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    shutil.rmtree(previous, ignore_errors=True)

    xbmc.executebuiltin("UpdateLocalAddons")
    monitor = xbmc.Monitor()
    waited = 0
    while not kodi_addons.is_installed(info.id) and waited < PICK_UP_SECONDS:
        if monitor.waitForAbort(1):
            return
        waited += 1
    try:
        jsonrpc.call("Addons.SetAddonEnabled", addonid=info.id, enabled=True)
    except jsonrpc.JsonRpcError as error:
        log(f"Couldn't turn on {info.id}: {error}", xbmc.LOGWARNING)
    log(f"Installed {info.id} {info.version} from {path}.")


def _unpack(path, addon_id, destination):
    """Unpack the add-on's folder from the zip into destination, refusing any file that would
    land outside it."""
    os.makedirs(destination)
    root = os.path.realpath(destination)
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.startswith(f"{addon_id}/"):
                continue
            target = os.path.realpath(os.path.join(destination, member.filename))
            if not target.startswith(root + os.sep):
                raise ZipAddonError("This zip has a file that would land outside the add-on's folder.")
            archive.extract(member, destination)
