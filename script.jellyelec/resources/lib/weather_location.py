"""Choosing the weather's location in JellyELEC: type a town, pick it from Open-Meteo's place
search, and JellyELEC writes it into the Open-Meteo weather add-on's settings, as the add-on's
own location search would.

The add-on keeps its first location in these settings (the add-on calls them loc1...):
    loc1      "Calgary, Alberta, CA": the name it shows
    loc1user  "Calgary": what was searched for
    loc1lat, loc1lon, loc1tz, loc1utz (use the place's time zone)
and when it last fetched each kind of data (loc1data, loc1map, loc1rv, loc1gc), cleared here
so the new location's weather is fetched straight away.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

import xbmc
import xbmcaddon

from resources.lib import keyboard, picker, popups
from resources.lib.kodi import ADDON_VERSION, log

OPEN_METEO = "weather.openmeteo"
SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
SEARCH_RESULTS = 10
TIMEOUT_SECONDS = 10
FETCHED_AT_SETTINGS = ("loc1data", "loc1map", "loc1rv", "loc1gc")
HEADING = "Weather location"


class Place:
    def __init__(self, result):
        self.name = result.get("name", "")
        self.region = result.get("admin1", "")
        self.country = result.get("country", "")
        self.country_code = result.get("country_code", "")
        self.latitude = result.get("latitude", 0)
        self.longitude = result.get("longitude", 0)
        self.time_zone = result.get("timezone", "")
        self.searched = self.name  # what was typed to find it

    @property
    def label(self):
        """As the add-on shows a place: "Calgary, Alberta, CA"."""
        return ", ".join(part for part in (self.name, self.region, self.country_code) if part)


def current():
    """The weather's location as the add-on shows it, or "" if there's none."""
    try:
        return xbmcaddon.Addon(OPEN_METEO).getSetting("loc1")
    except RuntimeError:
        return ""


def choose(searched=""):
    """Ask for a town and pick it. The Place, or None if cancelled or nothing was found."""
    while True:
        searched = keyboard.type_text("Town or city for the weather", searched)
        if not searched or not searched.strip():
            return None
        searched = searched.strip()
        progress = popups.Progress(cancellable=False)
        progress.create(HEADING, f"Looking for {searched}…")
        try:
            places = search(searched)
        except OSError as error:
            progress.close()
            log(f"Weather location search failed: {error}", xbmc.LOGWARNING)
            popups.ok(HEADING, "The search couldn't reach Open-Meteo. Check the network and try again.")
            return None
        progress.close()
        if not places:
            popups.ok(HEADING, f"Nothing found for \"{searched}\". Try the nearest larger town.")
            continue
        options = [(place.name, ", ".join(part for part in (place.region, place.country) if part))
                   for place in places]
        index = picker.choose(HEADING, options)
        if index is not None:
            places[index].searched = searched
            return places[index]


def search(name):
    """Places called name, the most likely first. Raises OSError if the search fails."""
    query = urllib.parse.urlencode({"name": name, "count": SEARCH_RESULTS, "language": "en",
                                    "format": "json"})
    request = urllib.request.Request(f"{SEARCH_URL}?{query}",
                                     headers={"User-Agent": f"JellyELEC/{ADDON_VERSION}"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            found = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, ValueError) as error:
        raise OSError(str(error)) from error
    return [Place(result) for result in found.get("results") or []]


def save(place):
    """Make place the add-on's first location, and have Kodi fetch its weather."""
    addon = xbmcaddon.Addon(OPEN_METEO)
    addon.setSetting("loc1", place.label)
    addon.setSetting("loc1user", place.searched)
    addon.setSetting("loc1lat", str(place.latitude))
    addon.setSetting("loc1lon", str(place.longitude))
    if place.time_zone:
        addon.setSetting("loc1tz", place.time_zone)
        addon.setSettingBool("loc1utz", True)
    for setting in FETCHED_AT_SETTINGS:
        addon.setSetting(setting, "")
    log(f"Weather location set to {place.label} ({place.latitude}, {place.longitude}).")
    xbmc.executebuiltin("Weather.Refresh")
