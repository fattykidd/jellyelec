"""Help, from the HT Black home screen's side panel: what each key does on each screen, so the
screens themselves don't carry hints.

The screens are listed down the left; the focused one's keys show on the right.
"""

import xbmcgui

from resources.lib import go_home
from resources.lib.kodi import screen

# Control IDs, matching htblack-help.xml (tools/htblack_xml.py).
SCREENS = 100
KEYS = 200

# (screen, its one-line summary, [(key, what it does)]).
PAGES = (
    ("Home", "The menu of your libraries, over a film you haven't seen yet", (
        ("UP / DOWN", "Move through your libraries, and Search"),
        ("OK", "Open the library (the guide, for Live TV)"),
        ("RIGHT", "The library's rows: Spotlight, Continue watching, Next up, Recently added"),
        ("LEFT", "Settings, the weather, and this help"),
        ("PLAY", "Play the film shown in the corner"),
        ("BACK", "To the top of the menu"),
        ("HOME", "Back here from any screen, however deep"),
    )),
    ("Library rows", "Right from a library on the home screen", (
        ("LEFT / RIGHT", "Along a row; past either end goes round to the other"),
        ("UP / DOWN", "Between the rows"),
        ("OK", "Open the title, or play it from Continue watching"),
        ("SPOTLIGHT", "Play or Details; Left and Right step through the spotlight's films"),
        ("UP", "From the Spotlight, in a film library: Need a suggestion?"),
        ("BACK", "To the start of the row, then to the menu"),
    )),
    ("A library", "Every film or show, as a wall of posters", (
        ("ARROWS", "Move through the posters; the panel shows the one in focus"),
        ("OK", "Open the title"),
        ("LEFT", "From the first column: filters and sorting"),
        ("BACK", "To the top, then out"),
    )),
    ("A film's page", "Icons down the left, the details beside the poster", (
        ("UP / DOWN", "Through the icons: Play, Cinema mode, Trailer, Audio and subtitles, "
                      "Watched, Favourite, Watch later, More"),
        ("OK", "Use the icon in focus"),
        ("RIGHT", "More of (genres, studio, directors), Cast and crew, More like this, "
                  "Special features"),
        ("LEFT / RIGHT", "Along a row; past either end goes round to the other"),
        ("BACK", "From the rows, back to the icons; from the icons, out"),
    )),
    ("Playing", "While a film or episode plays", (
        ("OK", "The player controls"),
        ("LEFT / RIGHT", "Skip back or on"),
        ("UP", "From the controls: the seek bar, where Left and Right jump a chapter"),
        ("DOWN", "From the controls: the title's details and plot"),
        ("BACK", "From a panel, back to the controls; otherwise the chapter list"),
    )),
    ("Need a suggestion?", "Three films for the evening, from a few questions", (
        ("MOOD", "Any of the genres you pick"),
        ("LENGTH", "How long you've got"),
        ("ERA", "When it was made"),
        ("SEEN IT?", "Only ones you haven't watched, or any"),
        ("FIND THREE", "Three films that fit, at random; Three more for others"),
        ("SURPRISE ME", "Picks from everything you haven't seen"),
    )),
)


def show_help():
    """Open Help. Returns when Back is pressed."""
    window = HelpWindow(*screen("jellyelec-help.xml"))
    window.doModal()
    del window


class HelpWindow(xbmcgui.WindowXMLDialog):

    _shown = None

    def onInit(self):
        if go_home.on_the_way(self):
            return
        screens = self.getControl(SCREENS)
        screens.reset()
        screens.addItems([xbmcgui.ListItem(label=name, offscreen=True) for name, _summary, _keys in PAGES])
        self.setFocusId(SCREENS)
        self._show(0)

    def onAction(self, action):
        if go_home.pressed(action):
            go_home.leave(self)
            return
        if action.getId() in (xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_PREVIOUS_MENU):
            self.close()
            return
        self._show(self.getControl(SCREENS).getSelectedPosition())

    def _show(self, index):
        if index == self._shown or not 0 <= index < len(PAGES):
            return
        self._shown = index
        name, summary, keys = PAGES[index]
        self.setProperty("page", name)
        self.setProperty("summary", summary)
        rows = self.getControl(KEYS)
        rows.reset()
        for key, what in keys:
            item = xbmcgui.ListItem(label=key, label2=what, offscreen=True)
            rows.addItem(item)
