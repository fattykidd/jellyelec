"""Settings › Picture and Sound › Menu sounds: Kodi's own setting for the clicks it plays as
you move around (Play GUI sounds), so it can be changed without leaving JellyELEC.

Some receivers lose the HDMI audio between the short clicks and take a few clicks to find it
again; turning the sounds off is the sure cure. The choices are Kodi's own, with its labels.
"""

import xbmc

from resources.lib import kodi_settings, picker
from resources.lib.kodi import log

SETTING = "audiooutput.guisoundmode"


def summary():
    """The current choice, as Kodi words it; "" if Kodi doesn't say."""
    try:
        current = kodi_settings.get_value(SETTING)
    except kodi_settings.KodiSettingError:
        return ""
    return next((label for value, label in kodi_settings.choices(SETTING) if value == current), "")


def change():
    options = kodi_settings.choices(SETTING)
    if not options:
        log(f"Kodi has no {SETTING} setting to change.", xbmc.LOGWARNING)
        return
    try:
        current = kodi_settings.get_value(SETTING)
        values = [value for value, _label in options]
        choice = picker.choose("Menu sounds", [(label, "") for _value, label in options],
                               values.index(current) if current in values else -1)
        if choice is not None:
            kodi_settings.set_value(SETTING, values[choice])
    except kodi_settings.KodiSettingError as error:
        log(f"Couldn't change the menu sounds: {error}", xbmc.LOGWARNING)
