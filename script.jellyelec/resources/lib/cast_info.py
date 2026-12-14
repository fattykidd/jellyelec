"""Cast info settings, and the pieces the person card, filmography and title pages share.

Settings › Cast Info:
- TMDB key: the user's own, free for personal use. With one, the person card offers a full
  filmography, and bios and photos for everyone; titles you don't have show where to watch
  them. Without one, the card uses what Jellyfin has, and Wikipedia.
- Biographies from Wikipedia: for when Jellyfin and TMDB have none.
- Where to watch: the country TMDB's where-to-watch is for. Automatic follows Kodi's region.
"""

import os

import xbmc
import xbmcaddon

from resources.lib import kodi_settings, qr_code
from resources.lib.kodi import ADDON_VERSION, PROFILE_PATH, log, setting
from resources.lib.tmdb import Tmdb, TmdbError

KEY_SETTING = "tmdb_key"
WIKIPEDIA_SETTING = "cast_wikipedia"
REGION_SETTING = "watch_region"  # a country code, or "" for automatic

# Kodi's region names that aren't TMDB's English country names.
REGION_ALIASES = {"USA": "US", "UK": "GB", "Korea": "KR", "Russia": "RU"}
FALLBACK_REGION = "US"

# Wikimedia asks for a User-Agent that says who's asking and where to reach them.
USER_AGENT = f"JellyELEC/{ADDON_VERSION} (https://github.com/fattykidd/jellyelec)"

QR_FOLDER = os.path.join(PROFILE_PATH, "qr")

_tmdb = None  # (key, client): kept, so its answers are kept for this session


def tmdb_key():
    return setting(KEY_SETTING).strip()


def set_tmdb_key(key):
    xbmcaddon.Addon().setSetting(KEY_SETTING, key.strip())


def tmdb():
    """A TMDB client with the user's key, or None without one."""
    global _tmdb
    key = tmdb_key()
    if not key:
        return None
    if _tmdb is None or _tmdb[0] != key:
        _tmdb = (key, Tmdb(key, language=language(), user_agent=USER_AGENT))
    return _tmdb[1]


def wikipedia_enabled():
    return xbmcaddon.Addon().getSettingBool(WIKIPEDIA_SETTING)


def toggle_wikipedia():
    addon = xbmcaddon.Addon()
    addon.setSettingBool(WIKIPEDIA_SETTING, not addon.getSettingBool(WIKIPEDIA_SETTING))


def language():
    """Kodi's language, as a two-letter code ("en")."""
    return (xbmc.getLanguage(xbmc.ISO_639_1) or "en").lower()


def watch_region():
    """The country code where-to-watch is for: the setting, or Kodi's region."""
    chosen = setting(REGION_SETTING).strip().upper()
    return chosen or _kodi_region_code() or FALLBACK_REGION


def region_summary():
    """The where-to-watch setting, for the Settings row."""
    chosen = setting(REGION_SETTING).strip().upper()
    if chosen:
        return country_name(chosen)
    return f"Automatic ({country_name(watch_region())})"


def country_name(code):
    names = _countries()
    return names.get(code, code)


def countries():
    """[(code, name)] for the where-to-watch choices, A to Z by name; empty without a key."""
    return sorted(_countries().items(), key=lambda pair: pair[1])


def set_region(code):
    xbmcaddon.Addon().setSetting(REGION_SETTING, code)


def qr_picture(text):
    """A QR code picture for a link, or "" if it couldn't be made."""
    try:
        return qr_code.picture(text, QR_FOLDER)
    except (OSError, qr_code.TooLong) as error:
        log(f"Couldn't make a QR code: {error}", xbmc.LOGWARNING)
        return ""


def _countries():
    client = tmdb()
    if client is None:
        return {}
    try:
        return client.countries()
    except TmdbError as error:
        log(f"Couldn't load TMDB's countries: {error}", xbmc.LOGWARNING)
        return {}


def _kodi_region_code():
    """Kodi's Region setting ("Canada", "USA (12h)") as a country code, or ""."""
    try:
        region = str(kodi_settings.get_value("locale.country") or "")
    except kodi_settings.KodiSettingError:
        return ""
    name = region.split(" (")[0].strip()
    if name in REGION_ALIASES:
        return REGION_ALIASES[name]
    for code, english in _countries().items():
        if english.casefold() == name.casefold():
            return code
    return ""
