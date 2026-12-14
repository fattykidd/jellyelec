"""A person's short biography from Wikipedia: the opening of their article.

Only for people in film and TV: a page about someone else with the same name, or a list of
people with that name, isn't used. No account or key is needed. Wikipedia's text is under
CC BY-SA, so wherever it shows, it's credited.

This module has no Kodi imports, so it can be tested on a PC.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

REQUEST_TIMEOUT = 10
CREDIT = "From Wikipedia, under CC BY-SA"

# Words that show a page is about someone in film or TV, in its one-line description or its
# opening (English; in other languages only an exact page title is trusted).
FILM_WORDS = ("actor", "actress", "director", "filmmaker", "screenwriter", "producer", "comedian",
              "voice", "performer", "television", "film", "stunt", "presenter", "entertainer")
# Titles tried after the plain name, for people who share a name with someone else.
QUALIFIERS = ("actor", "actress", "director", "filmmaker")


def biography(name, language="en", user_agent="JellyELEC"):
    """(the opening of the person's article, its address), or None if Wikipedia has nothing
    that's clearly about them."""
    for title in (name, *(f"{name} ({qualifier})" for qualifier in QUALIFIERS)):
        page = _summary(title, language, user_agent)
        if page and _about_film(page, language):
            extract = (page.get("extract") or "").strip()
            address = ((page.get("content_urls") or {}).get("desktop") or {}).get("page", "")
            if extract:
                return extract, address
    return None


def _about_film(page, language):
    if page.get("type") != "standard":
        return False  # a list of people with the name, or nothing found
    if language != "en":
        return True
    words = f"{page.get('description', '')} {page.get('extract', '')[:300]}".casefold()
    return any(word in words for word in FILM_WORDS)


def _summary(title, language, user_agent):
    quoted = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = f"https://{language}.wikipedia.org/api/rest_v1/page/summary/{quoted}?redirect=true"
    # Wikimedia asks for a User-Agent that says who's asking and where to reach them.
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": user_agent})
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, OSError, ValueError):
        return None
