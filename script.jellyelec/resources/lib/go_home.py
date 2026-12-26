"""The remote's Home key: back to the home screen from however deep you are.

Home reaches JellyELEC as Kodi's context menu action (the Unfolded Circle integration sends it
so). Pressed on any of JellyELEC's screens, it closes that screen and leaves a note on Kodi's
home window; each screen underneath sees the note as it comes back into view and closes too,
until the home screen, which clears it and shows the menu. During playback Kodi has the key,
so it can't stop a film by accident.
"""

import xbmcgui

from resources.lib.key_requests import HOME_WINDOW_ID

PROPERTY = "script.jellyelec.go_home"


def pressed(action):
    """Whether this key press is Home."""
    return action.getId() == xbmcgui.ACTION_CONTEXT_MENU


def leave(window):
    """Home on a screen: close it, and every screen under it on the way home."""
    xbmcgui.Window(HOME_WINDOW_ID).setProperty(PROPERTY, "true")
    window.close()


def on_the_way(window):
    """Call first in a screen's onInit: True (and the screen closes) while on the way home."""
    if xbmcgui.Window(HOME_WINDOW_ID).getProperty(PROPERTY) != "true":
        return False
    window.close()
    return True


def arrived():
    """The home screen is showing again: Home has done its job. True if it was on the way."""
    home = xbmcgui.Window(HOME_WINDOW_ID)
    was = home.getProperty(PROPERTY) == "true"
    home.clearProperty(PROPERTY)
    return was
