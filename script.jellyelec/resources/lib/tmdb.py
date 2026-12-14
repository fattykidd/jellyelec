"""A small client for The Movie Database (TMDB): people, their filmographies, and titles with
where to watch them.

TMDB's API is free for personal, non-commercial use, as long as TMDB is credited. Each user
brings their own key (Settings › Cast Info); JellyELEC doesn't ship one. Both kinds TMDB
gives work: the API Read Access Token, or the shorter API Key.

This module has no Kodi imports, so it can be tested on a PC.
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.themoviedb.org/3"
IMAGES = "https://image.tmdb.org/t/p/"
WEBSITE = "https://www.themoviedb.org"
SIGN_UP_PAGE = "https://www.themoviedb.org/settings/api"
REQUEST_TIMEOUT = 10

# The credit TMDB asks for, wherever its data shows.
CREDIT = "This product uses the TMDB API but is not endorsed or certified by TMDB."

# TMDB's genres for chat shows and news: appearances there are as themselves, not roles.
TALK_AND_NEWS = {10767, 10763}
# Crew jobs worth listing next to acting roles.
CREW_JOBS = {"Director", "Writer", "Screenplay", "Creator"}

V3_KEY = re.compile(r"^[0-9a-f]{32}$")


class TmdbError(Exception):
    """TMDB couldn't be reached, or didn't answer."""


class KeyRejected(TmdbError):
    """TMDB said the key isn't valid."""


class Tmdb:
    """language: for names, biographies and plots, as a language tag such as "en-CA"."""

    def __init__(self, key, language="en-US", user_agent="JellyELEC"):
        self.key = key.strip()
        self.language = language
        self.user_agent = user_agent
        self._cache = {}

    def check(self):
        """True if TMDB accepts the key. Raises TmdbError if TMDB can't be reached."""
        try:
            return bool(self._get("/authentication").get("success"))
        except KeyRejected:
            return False

    def person(self, tmdb_id):
        """A person, with their credits and other sites' IDs."""
        return self._get(f"/person/{tmdb_id}", append_to_response="combined_credits,external_ids")

    def find_person(self, name):
        """The TMDB ID of the best match for a name, or None: an exact name match first, the
        most popular otherwise."""
        results = self._get("/search/person", query=name, include_adult="false").get("results") or []
        exact = [person for person in results if person.get("name", "").casefold() == name.casefold()]
        best = (exact or results)[:1]
        return best[0]["id"] if best else None

    def title(self, kind, tmdb_id):
        """A movie (kind "movie") or show ("tv"), with where to watch it in every country."""
        return self._get(f"/{kind}/{tmdb_id}", append_to_response="watch/providers")

    def countries(self):
        """{country code: English name} for every country TMDB knows."""
        return {country["iso_3166_1"]: country.get("english_name", country["iso_3166_1"])
                for country in self._get("/configuration/countries", language=None)}

    # The answers, made simpler ------------------------------------------------------

    @staticmethod
    def filmography(person):
        """What the person has been in, newest first (and those still to come before that), each once (an actor who also directed
        a film has one entry, with both jobs): dicts with kind ("movie" or "tv"), id, title,
        year, role and poster (a path for image())."""
        credits = person.get("combined_credits") or {}
        entries = {}
        for credit in credits.get("cast") or []:
            if TALK_AND_NEWS.intersection(credit.get("genre_ids") or ()):
                continue
            role = (credit.get("character") or "").strip()
            if role.casefold() in ("himself", "herself", "themselves", "self") or role.startswith("Self"):
                continue
            _add_credit(entries, credit, role)
        for credit in credits.get("crew") or []:
            if credit.get("job") in CREW_JOBS:
                _add_credit(entries, credit, credit["job"])
        # Undated ones are still to come, so they go first.
        return sorted(entries.values(), key=lambda entry: entry["date"] or "9999", reverse=True)

    @staticmethod
    def providers(title, country):
        """Where to watch a title in a country: (streaming services, services to rent or
        buy from), each a list of names. Streaming includes free and with-ads services."""
        found = ((title.get("watch/providers") or {}).get("results") or {}).get(country) or {}

        def names(*groups):
            result = []
            for group in groups:
                for provider in sorted(found.get(group) or [], key=lambda p: p.get("display_priority", 99)):
                    name = provider.get("provider_name")
                    if name and name not in result:
                        result.append(name)
            return result

        return names("flatrate", "free", "ads"), names("rent", "buy")

    @staticmethod
    def image(path, size="w342"):
        """The address of a TMDB picture, or "" if there isn't one."""
        return f"{IMAGES}{size}{path}" if path else ""

    @staticmethod
    def page(kind, tmdb_id):
        """The title's or person's page on TMDB's website (kind "movie", "tv" or "person")."""
        return f"{WEBSITE}/{kind}/{tmdb_id}"

    # Requests -------------------------------------------------------------------------

    def _get(self, path, language="", **params):
        """language: "" for this client's, None for none."""
        language = self.language if language == "" else language
        if language:
            params["language"] = language
        headers = {"Accept": "application/json", "User-Agent": self.user_agent}
        if V3_KEY.match(self.key):
            params["api_key"] = self.key
        else:
            headers["Authorization"] = f"Bearer {self.key}"
        query = urllib.parse.urlencode(params)
        url = f"{API}{path}?{query}" if query else f"{API}{path}"
        if url in self._cache:
            return self._cache[url]
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers),
                                        timeout=REQUEST_TIMEOUT) as response:
                answer = json.loads(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 401:
                raise KeyRejected("TMDB didn't accept the key.") from error
            raise TmdbError(f"TMDB answered HTTP {error.code} for {path}.") from error
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise TmdbError(f"Couldn't reach TMDB: {error}") from error
        self._cache[url] = answer
        return answer


def _add_credit(entries, credit, role):
    kind = credit.get("media_type")
    if kind not in ("movie", "tv") or not credit.get("id"):
        return
    key = (kind, credit["id"])
    if key in entries:
        if role and role not in entries[key]["role"].split(" · "):
            entries[key]["role"] = f"{entries[key]['role']} · {role}" if entries[key]["role"] else role
        return
    date = credit.get("release_date") if kind == "movie" else credit.get("first_air_date")
    entries[key] = {
        "kind": kind,
        "id": credit["id"],
        "title": credit.get("title") or credit.get("name") or "",
        "date": date or "",
        "year": (date or "")[:4],
        "role": role,
        "poster": credit.get("poster_path") or "",
    }
