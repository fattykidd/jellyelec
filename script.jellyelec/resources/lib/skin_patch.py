"""Keeping JellyELEC's startup screen, player screens and fonts in the skin Kodi actually uses.

JellyELEC images patch the skins built into the system: the startup screen shows JellyELEC's
splash instead of Kodi's home screen, the full-screen video window, OSD and seek bar are
JellyELEC's (with the textures they use), as are the notification and busy spinner, and
JellyELEC's fonts are added. But a skin can also be
installed or updated into Kodi's own add-on folder (/storage/.kodi/addons), and Kodi then uses
that copy instead, without the patches, so Kodi's home screen flashes up at boot again.

So at each start, JellyELEC checks the active skin: if it's a copy in Kodi's add-on folder
(which can be written to, unlike the system), and Kodi is using it (not an older copy left
behind by a newer image, which Kodi ignores), it gets the same patches remaster.sh makes. They
take effect from the next time Kodi starts. The files come from resources/skin_patch/, the
same ones remaster.sh uses.
"""

import os
import re
import shutil

import xbmcvfs

from resources.lib import kodi_settings
from resources.lib.kodi import ADDON_PATH, log

PATCH_DIR = os.path.join(ADDON_PATH, "resources", "skin_patch")
MEDIA_DIR = os.path.join(ADDON_PATH, "resources", "skins", "Default", "media")
# The skin's own screens that JellyELEC replaces, from PATCH_DIR.
SKIN_WINDOWS = ("Startup.xml", "VideoFullScreen.xml", "VideoOSD.xml", "DialogSeekBar.xml",
                "Custom_1109_TopBarOverlay.xml", "DialogNotification.xml", "DialogBusy.xml",
                "DialogBusyNoCancel.xml")
# Textures those screens use, from MEDIA_DIR: the OSD's icons, and these.
SKIN_TEXTURES = ("jellyelec-pill.png", "jellyelec-white.png", "jellyelec-fade-bottom.png",
                 "jellyelec-badge-filled.png", "jellyelec-spinner-ring.png", "jellyelec-spinner-arc.png",
                 "jellyelec-startcard.png", "jellyelec-startcard-accent.png", "jellyelec-startcard-badge.png",
                 "jellyelec-startcard-badge-hdr.png", "jellyelec-startcard-badge-immersive.png",
                 # The OSD's About panel, the Jellyfin web style's Cinema mode buttons, and the
                 # chapter preview's rounded corners.
                 "jellyelec-box.png", "jellyelec-focus-pill.png", "jellyelec-mask-landscape.png")
OSD_ICON_PREFIX = "jellyelec-osd-"
# The Sound view's textures (sound_view.py), copied by their prefix like the OSD's icons.
SOUND_PREFIX = "jellyelec-sound-"
FONT_DEFINITIONS = os.path.join(PATCH_DIR, "jellyelec-fonts.xml")
FONTS_DIR = os.path.join(PATCH_DIR, "fonts")
FONT_FILE_ENDINGS = (".ttf", ".otf")

# One font definition in jellyelec-fonts.xml, and the name inside it.
FONT_DEFINITION = re.compile(r"<font>.*?</font>", re.S)
FONT_NAME = re.compile(r"<name>(.*?)</name>")
# The version in an add-on's addon.xml: <addon id="..." version="8.8.28" ...>.
ADDON_VERSION = re.compile(r"<addon\b[^>]*\bversion=\"([^\"]+)\"")


def patch_active_skin():
    """Patch the active skin if it's a copy in Kodi's add-on folder. Returns True if anything
    changed (it shows from the next start)."""
    try:
        skin_id = kodi_settings.get_value("lookandfeel.skin")
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't tell which skin is in use: {error}")
        return False
    skin_dir = xbmcvfs.translatePath(f"special://home/addons/{skin_id}")
    if not os.path.isdir(os.path.join(skin_dir, "xml")):
        return False  # the system's own copy, patched when the image was made
    system_dir = xbmcvfs.translatePath(f"special://xbmc/addons/{skin_id}")
    if _version(system_dir) > _version(skin_dir):
        # Kodi ignores an add-on folder copy older than the system's: a newer image brought a
        # newer skin. Patching the old copy would change nothing.
        log(f"{skin_id} in Kodi's add-on folder ({_version_text(skin_dir)}) is older than the "
            f"system's ({_version_text(system_dir)}), so Kodi uses the system's, which the image "
            "patched; nothing to patch.")
        return False

    changed = _patch_windows(skin_dir)
    changed = _patch_fonts(skin_dir) or changed
    if changed:
        log(f"Patched {skin_id} in Kodi's add-on folder (startup screen, player screens, fonts); "
            "it takes effect from the next start.")
    return changed


def _version_text(addon_dir):
    """An add-on's version, from its addon.xml ("" if there's none)."""
    try:
        with open(os.path.join(addon_dir, "addon.xml"), encoding="utf-8") as addon_xml:
            match = ADDON_VERSION.search(addon_xml.read())
    except OSError:
        return ""
    return match.group(1) if match else ""


def _version(addon_dir):
    """An add-on's version as numbers, for comparing: (8, 8, 28); () if there's none."""
    return tuple(int(part) for part in re.findall(r"\d+", _version_text(addon_dir)))


def _patch_windows(skin_dir):
    """Copy in JellyELEC's screens, and the textures they use, where they differ."""
    changed = False
    for name in SKIN_WINDOWS:
        changed = _copy_if_changed(os.path.join(PATCH_DIR, name), os.path.join(skin_dir, "xml", name)) or changed
    textures = list(SKIN_TEXTURES) + [name for name in os.listdir(MEDIA_DIR)
                                      if name.startswith((OSD_ICON_PREFIX, SOUND_PREFIX))]
    media = os.path.join(skin_dir, "media")
    os.makedirs(media, exist_ok=True)
    for name in textures:
        changed = _copy_if_changed(os.path.join(MEDIA_DIR, name), os.path.join(media, name)) or changed
    return changed


def _copy_if_changed(source, target):
    if _same_contents(source, target):
        return False
    shutil.copyfile(source, target)
    return True


def _patch_fonts(skin_dir):
    changed = False
    fonts_dir = os.path.join(skin_dir, "fonts")
    os.makedirs(fonts_dir, exist_ok=True)
    for name in os.listdir(FONTS_DIR):
        if name.endswith(FONT_FILE_ENDINGS) and not os.path.exists(os.path.join(fonts_dir, name)):
            shutil.copyfile(os.path.join(FONTS_DIR, name), os.path.join(fonts_dir, name))
            changed = True

    font_xml = os.path.join(skin_dir, "xml", "Font.xml")
    with open(font_xml, encoding="utf-8") as file:
        text = file.read()
    missing = _missing_fonts(text)
    if missing:
        # The same change remaster.sh makes: JellyELEC's fonts in every fontset. Each font is
        # added if it isn't there yet, so a font added in a later version goes in too.
        with open(font_xml, "w", encoding="utf-8") as file:
            file.write(text.replace("</fontset>", "\n".join(missing) + "\n</fontset>"))
        changed = True
    return changed


def _missing_fonts(font_xml_text):
    """JellyELEC's font definitions that Font.xml doesn't have yet."""
    with open(FONT_DEFINITIONS, encoding="utf-8") as file:
        definitions = FONT_DEFINITION.findall(re.sub(r"<!--.*?-->", "", file.read(), flags=re.S))
    return [
        definition for definition in definitions
        if f"<name>{FONT_NAME.search(definition).group(1)}</name>" not in font_xml_text
    ]


def _same_contents(path_a, path_b):
    try:
        with open(path_a, "rb") as a, open(path_b, "rb") as b:
            return a.read() == b.read()
    except OSError:
        return False
