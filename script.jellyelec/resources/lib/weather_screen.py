"""Weather, from the HT Black home screen's side panel (mockup 10): the conditions now down the
left (temperature, feels like, wind, humidity, sunrise and sunset), the next hours and the
week beside them.

It reads what Kodi's weather add-on has fetched, which Kodi keeps on its Weather window's
properties. Add-ons differ: whatever one doesn't give (hourly forecasts, say) is left off
rather than shown empty.
"""

import re

import xbmc
import xbmcgui

from resources.lib import go_home, weather
from resources.lib.kodi import screen

# Control IDs, matching htblack-weather.xml (tools/htblack_xml.py).
HOURS = 100
DAYS = 200

# Kodi's Weather window, where the weather add-on leaves its forecast.
WEATHER_WINDOW_ID = 12600
HOURS_SHOWN = 8
DAYS_SHOWN = 7

CLOSE_ACTIONS = (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU)


def show_weather():
    """Open the forecast. Returns when Back is pressed."""
    window = WeatherWindow(*screen("jellyelec-weather.xml"))
    window.doModal()
    del window


class WeatherWindow(xbmcgui.WindowXMLDialog):

    def onInit(self):
        if go_home.on_the_way(self):
            return
        forecast = xbmcgui.Window(WEATHER_WINDOW_ID)
        get = forecast.getProperty
        self.setProperty("location", xbmc.getInfoLabel("Weather.Location") or get("Current.Location"))
        self.setProperty("temperature", _degrees(get("Current.Temperature")) or xbmc.getInfoLabel("Weather.Temperature"))
        self.setProperty("conditions", get("Current.Condition") or xbmc.getInfoLabel("Weather.Conditions"))
        self.setProperty("icon", weather.icon())
        facts = (
            ("Feels like", _degrees(get("Current.FeelsLike"))),
            ("Wind", " ".join(part for part in (get("Current.WindDirection"), get("Current.Wind")) if part)),
            ("Humidity", get("Current.Humidity")),
            ("Sunrise", get("Today.Sunrise")),
            ("Sunset", get("Today.Sunset")),
        )
        shown = [(name, value) for name, value in facts if value]
        for number in range(1, len(facts) + 1):
            name, value = shown[number - 1] if number <= len(shown) else ("", "")
            self.setProperty(f"fact_{number}_name", name)
            self.setProperty(f"fact_{number}_value", value)

        self._fill_hours(get)
        self._fill_days(get)
        self.setFocusId(DAYS)

    def onAction(self, action):
        if action.getId() in CLOSE_ACTIONS:
            self.close()
        elif go_home.pressed(action):
            go_home.leave(self)

    def _fill_hours(self, get):
        hours = self.getControl(HOURS)
        hours.reset()
        for number in range(1, HOURS_SHOWN + 1):
            time = get(f"Hourly.{number}.Time")
            temperature = _degrees(get(f"Hourly.{number}.Temperature"))
            if not time or not temperature:
                break
            item = xbmcgui.ListItem(label=time, label2=temperature, offscreen=True)
            item.setArt({"icon": weather.icon_for_code(get(f"Hourly.{number}.FanartCode")
                                                         or get(f"Hourly.{number}.OutlookIcon"))})
            hours.addItem(item)
        self.setProperty("has_hours", "true" if hours.size() else "")

    def _fill_days(self, get):
        days = []
        for number in range(DAYS_SHOWN):
            # Newer add-ons give Daily.1 to Daily.7; older ones Day0 to Day6.
            daily = f"Daily.{number + 1}."
            if get(daily + "ShortDay") or get(daily + "LongDay"):
                name = get(daily + "LongDay") or get(daily + "ShortDay")
                high, low = get(daily + "HighTemperature"), get(daily + "LowTemperature")
                outlook, code = get(daily + "Outlook"), get(daily + "FanartCode") or get(daily + "OutlookIcon")
            elif get(f"Day{number}.Title"):
                name = get(f"Day{number}.Title")
                high, low = get(f"Day{number}.HighTemp"), get(f"Day{number}.LowTemp")
                outlook, code = get(f"Day{number}.Outlook"), get(f"Day{number}.FanartCode") or get(f"Day{number}.OutlookIcon")
            else:
                break
            days.append((name, _number(high), _number(low), outlook, code))

        # One scale for the week, so each day's bar shows where its range sits among the rest.
        temperatures = [value for _, high, low, _, _ in days for value in (high, low) if value is not None]
        coldest, warmest = (min(temperatures), max(temperatures)) if temperatures else (0, 1)
        span = max(warmest - coldest, 1)

        rows = self.getControl(DAYS)
        rows.reset()
        for index, (name, high, low, outlook, code) in enumerate(days):
            item = xbmcgui.ListItem(label="Today" if index == 0 else name, label2=outlook, offscreen=True)
            item.setArt({"icon": weather.icon_for_code(code)})
            item.setProperty("high", f"{high}°" if high is not None else "")
            item.setProperty("low", f"{low}°" if low is not None else "")
            if high is not None and low is not None:
                start = 100 * (low - coldest) / span
                end = 100 * (high - coldest) / span
                item.setProperty("range", f"{start:.1f},{max(end, start + 2):.1f}")
            rows.addItem(item)


def _number(text):
    """-6 from "-6°C", "−6 °C" or "-6"; None if there's no number."""
    match = re.search(r"[-−]?\d+", text or "")
    return int(match.group().replace("−", "-")) if match else None


def _degrees(text):
    """"-7°" from "-7°C" or "-7", for the big numbers; "" if there's none."""
    value = _number(text)
    return f"{value}°" if value is not None else ""
