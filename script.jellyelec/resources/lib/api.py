"""A small Jellyfin API client.

This module has no Kodi imports, so it can be tested on a PC.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

CLIENT_NAME = "JellyELEC"
REQUEST_TIMEOUT = 10

# Jellyfin measures time in ticks of 100 nanoseconds.
TICKS_PER_SECOND = 10_000_000


class JellyfinError(Exception):
    """Something went wrong talking to the server."""


class NotAllowed(JellyfinError):
    """The signed-in user isn't allowed to do that (it needs an administrator)."""


class ServerUnreachable(JellyfinError):
    """The server could not be reached at all."""


class AuthenticationFailed(JellyfinError):
    """The server rejected the username and password, or the saved token."""


def normalize_server_url(text):
    """Turn what the user typed into a clean server URL.

    "192.168.1.10:8096" becomes "http://192.168.1.10:8096".
    """
    url = text.strip().rstrip("/")
    if url and "://" not in url:
        url = "http://" + url
    return url


class JellyfinClient:
    """Talks to one Jellyfin server on behalf of one device."""

    def __init__(self, server_url, device_id, device_name, version, token="", user_id=""):
        self.server_url = normalize_server_url(server_url)
        self.device_id = device_id
        self.device_name = device_name
        self.version = version
        self.token = token
        self.user_id = user_id

    # Server -----------------------------------------------------------------

    def get_public_info(self):
        """Basic server details. Works without signing in."""
        return self._request("GET", "/System/Info/Public")

    # Users ------------------------------------------------------------------

    def authenticate(self, username, password):
        """Sign in and keep the access token for later requests."""
        result = self._request(
            "POST",
            "/Users/AuthenticateByName",
            body={"Username": username, "Pw": password},
        )
        self.token = result["AccessToken"]
        self.user_id = result["User"]["Id"]
        return result["User"]

    def quick_connect_enabled(self):
        """Whether the server allows signing in with a Quick Connect code."""
        try:
            return bool(self._request("GET", "/QuickConnect/Enabled"))
        except JellyfinError:
            return False

    def initiate_quick_connect(self):
        """Start a Quick Connect sign-in. Returns the code to show and the secret to check with."""
        return self._request("POST", "/QuickConnect/Initiate")

    def quick_connect_approved(self, secret):
        """True once someone has approved this Quick Connect code."""
        query = urllib.parse.urlencode({"secret": secret})
        return bool(self._request("GET", f"/QuickConnect/Connect?{query}").get("Authenticated"))

    def authenticate_with_quick_connect(self, secret):
        """Finish an approved Quick Connect sign-in and keep the access token."""
        result = self._request(
            "POST", "/Users/AuthenticateWithQuickConnect", body={"Secret": secret}
        )
        self.token = result["AccessToken"]
        self.user_id = result["User"]["Id"]
        return result["User"]

    def get_current_user(self):
        """The signed-in user. Fails with AuthenticationFailed if the token is no longer valid."""
        return self._request("GET", "/Users/Me")

    # Libraries and items ----------------------------------------------------

    def get_libraries(self):
        """The signed-in user's libraries (Movies, TV shows, and so on)."""
        return self._request("GET", f"/Users/{self.user_id}/Views")["Items"]

    def get_resume_items(self, library_id, limit=24):
        """Partly watched movies and episodes in one library, most recent first."""
        query = urllib.parse.urlencode({
            "ParentId": library_id,
            "Limit": limit,
            "MediaTypes": "Video",
            "Fields": "Overview",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items/Resume?{query}")["Items"]

    def get_latest_items(self, library_id, limit=24):
        """Most recently added items in one library. New episodes are grouped under their show."""
        query = urllib.parse.urlencode({
            "ParentId": library_id,
            "Limit": limit,
            "GroupItems": "true",
            "Fields": "Overview",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items/Latest?{query}") or []

    def get_random_items(self, library_id, item_type, limit=24):
        """A random selection of movies or shows from one library."""
        return self._get_items(library_id, item_type, sort_by="Random", limit=limit)

    def get_spotlight_items(self, library_id, item_type, limit=10):
        """A random few unwatched movies or shows from one library, with fanart, for the home
        screen's spotlight to cycle through."""
        extra = {"Filters": "IsUnplayed", "ImageTypes": "Backdrop"}
        return self._get_items(library_id, item_type, sort_by="Random", limit=limit, extra=extra)

    def get_library_items(self, library_id, item_type, group_collections=False, query=None,
                          sort_by="SortName", sort_order="Ascending"):
        """Every movie or show in one library, A to Z unless sort_by says otherwise.

        group_collections: show each collection once in place of the movies in it.
        query: more of Jellyfin's Items parameters, to filter by (library_filters.py makes them).
        """
        extra = {"CollapseBoxSetItems": "true" if group_collections else "false",
                 "SortOrder": sort_order, **(query or {})}
        return self._get_items(library_id, item_type, sort_by=sort_by, extra=extra)

    def get_collection_list(self, query=None, sort_by="SortName", sort_order="Ascending"):
        """Every movie collection, with artwork, for the library grid's Show › Collections."""
        params = {
            "Recursive": "true",
            "IncludeItemTypes": "BoxSet",
            "SortBy": sort_by,
            "SortOrder": sort_order,
            "Fields": "Overview,Genres",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
            **(query or {}),
        }
        query_string = urllib.parse.urlencode(params)
        return self._request("GET", f"/Users/{self.user_id}/Items?{query_string}")["Items"]

    def get_filter_values(self, library_id, item_type):
        """What a library's titles can be filtered by: {"Genres": [names], "OfficialRatings":
        [...], "Years": [...]}, from Jellyfin's own list."""
        query = urllib.parse.urlencode({
            "UserId": self.user_id,
            "ParentId": library_id,
            "IncludeItemTypes": item_type,
        })
        return self._request("GET", f"/Items/Filters?{query}") or {}

    def get_studio_names(self, library_id, item_type):
        """The studios (or networks, for shows) of a library's titles, A to Z."""
        query = urllib.parse.urlencode({
            "UserId": self.user_id,
            "ParentId": library_id,
            "IncludeItemTypes": item_type,
            "Recursive": "true",
            "EnableImages": "false",
        })
        return [studio["Name"] for studio in self._request("GET", f"/Studios?{query}")["Items"]]

    def get_titles_with(self, genre_id=None, studio_id=None, person_id=None, newest_first=False):
        """Every movie and show, across all libraries, with a genre, from a studio, or with a
        person in its cast or crew, A to Z (or newest first). Give one of the three."""
        params = {
            "Recursive": "true",
            "IncludeItemTypes": "Movie,Series",
            "SortBy": "PremiereDate,SortName" if newest_first else "SortName",
            "SortOrder": "Descending" if newest_first else "Ascending",
            "Fields": "Overview,ProviderIds",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        }
        if genre_id:
            params["GenreIds"] = genre_id
        if studio_id:
            params["StudioIds"] = studio_id
        if person_id:
            params["PersonIds"] = person_id
        query = urllib.parse.urlencode(params)
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    # Search ----------------------------------------------------------------

    def search_items(self, term, item_types, limit=24):
        """Titles of the given types (Jellyfin's names, comma-separated) whose names match term,
        across every library."""
        params = {
            "searchTerm": term,
            "IncludeItemTypes": item_types,
            "Recursive": "true",
            "Limit": limit,
            "Fields": "Overview",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
            "EnableTotalRecordCount": "false",
        }
        query = urllib.parse.urlencode(params)
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def search_people(self, term, limit=16):
        """Actors, directors and other people whose names match term."""
        query = urllib.parse.urlencode({
            "searchTerm": term,
            "userId": self.user_id,
            "limit": limit,
            "enableImageTypes": "Primary",
            "imageTypeLimit": 1,
        })
        return self._request("GET", f"/Persons?{query}")["Items"]

    def get_guide(self, start, end):
        """Every Live TV programme still on at start or starting before end (ISO times), soonest
        first, with its picture and its channel's name and logo. Jellyfin's guide can't be
        searched by title, so search matches these itself."""
        body = {
            "UserId": self.user_id,
            "MinEndDate": start,
            "MaxStartDate": end,
            "SortBy": ["StartDate"],
            "Fields": ["Overview", "ChannelInfo"],
            "EnableImages": True,
            "ImageTypeLimit": 1,
            "EnableImageTypes": ["Primary"],
            "EnableUserData": False,
            "EnableTotalRecordCount": False,
        }
        return self._request("POST", "/LiveTv/Programs", body=body)["Items"]

    def get_collection_items(self, collection_id):
        """The movies (or shows) in a collection, in release order."""
        return self._get_items(
            collection_id, item_type=None, sort_by="PremiereDate,SortName", recursive=False
        )

    def get_collections(self):
        """Every movie collection, with the TMDB IDs Jellyfin made them from."""
        query = urllib.parse.urlencode({
            "IncludeItemTypes": "BoxSet",
            "Recursive": "true",
            "Fields": "ProviderIds",
            "EnableImages": "false",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def get_all_movies(self):
        """Every movie, across all libraries, with just what Something to watch filters on:
        genres, length, year and whether it's been watched (and its poster)."""
        query = urllib.parse.urlencode({
            "Recursive": "true",
            "IncludeItemTypes": "Movie",
            "Fields": "Genres",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary",
            "EnableTotalRecordCount": "false",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def get_random_movies(self, limit):
        """A handful of movies from all libraries, at random, with what the screensaver shows:
        plot, genres, director, age rating and the files' video and audio."""
        query = urllib.parse.urlencode({
            "Recursive": "true",
            "IncludeItemTypes": "Movie",
            "SortBy": "Random",
            "Limit": limit,
            "Fields": "Overview,Genres,People,MediaSources",
            "EnableImageTypes": "Primary,Backdrop,Logo",
            "ImageTypeLimit": 1,
            "EnableTotalRecordCount": "false",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def get_movies_with_trailers(self, limit, unplayed=None):
        """Movies from all libraries, at random, that Jellyfin says have a trailer (a file of
        their own, or online). unplayed: True for only those not watched yet."""
        params = {
            "Recursive": "true",
            "IncludeItemTypes": "Movie",
            "HasTrailer": "true",
            "SortBy": "Random",
            "Limit": limit,
            "Fields": "Genres",
            "EnableImageTypes": "Primary,Backdrop,Logo",
            "ImageTypeLimit": 1,
            "EnableTotalRecordCount": "false",
        }
        if unplayed:
            params["IsPlayed"] = "false"
        query = urllib.parse.urlencode(params)
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def get_items_by_ids(self, item_ids):
        """A few items by their IDs, with their plots and genres, in no particular order."""
        query = urllib.parse.urlencode({
            "Ids": ",".join(item_ids),
            "Fields": "Overview,Genres",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        })
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def get_next_up(self, series_id):
        """The next episode to watch in a show, or None if there isn't one."""
        items = self._get_shows_items("/Shows/NextUp", SeriesId=series_id, Limit=1)
        return items[0] if items else None

    def get_next_up_items(self, library_id, limit=24):
        """The next episode to watch in each show you're partway through, in one library."""
        return self._get_shows_items("/Shows/NextUp", ParentId=library_id, Limit=limit)

    def get_seasons(self, series_id):
        """A show's seasons, with how many episodes in each are unwatched."""
        return self._get_shows_items(f"/Shows/{series_id}/Seasons")

    def get_episodes(self, series_id, season_id):
        """Every episode in one season, in order."""
        return self._get_shows_items(f"/Shows/{series_id}/Episodes", SeasonId=season_id)

    def get_first_episode(self, series_id):
        """The show's first episode, or None if it has none."""
        items = self._get_shows_items(f"/Shows/{series_id}/Episodes", Limit=1)
        return items[0] if items else None

    def get_next_episode(self, episode):
        """The episode after this one in its show, crossing into the next season; None after
        the last."""
        series_id = episode.get("SeriesId")
        if not series_id:
            return None
        items = self._get_shows_items(f"/Shows/{series_id}/Episodes", StartItemId=episode["Id"], Limit=2)
        if len(items) == 2 and items[0].get("Id") == episode["Id"]:
            return items[1]
        return None

    def get_intro_and_credits(self, item_id):
        """Where an episode's intro and credits are, from Intro Skipper: (intro, credits), each
        (start, end) in seconds, or None where it isn't known.

        Newer Jellyfin keeps Intro Skipper's markers as media segments; older setups have them
        only from the plugin's own address. Either is tried, and nothing found is no error.
        """
        intro = credits = None
        try:
            query = urllib.parse.urlencode([("includeSegmentTypes", "Intro"), ("includeSegmentTypes", "Outro")])
            for segment in self._request("GET", f"/MediaSegments/{item_id}?{query}").get("Items") or []:
                span = (segment.get("StartTicks", 0) / TICKS_PER_SECOND, segment.get("EndTicks", 0) / TICKS_PER_SECOND)
                if span[1] <= span[0]:
                    continue
                if segment.get("Type") == "Intro" and intro is None:
                    intro = span
                elif segment.get("Type") == "Outro" and credits is None:
                    credits = span
        except JellyfinError:
            pass  # a server without media segments
        if intro or credits:
            return intro, credits
        try:
            markers = self._request("GET", f"/Episode/{item_id}/IntroSkipperSegments") or {}
        except JellyfinError:
            return None, None  # no Intro Skipper, or nothing for this episode
        return _plugin_span(markers.get("Introduction")), _plugin_span(markers.get("Credits"))

    def get_item(self, item_id):
        """Full details of one item, including its files and their audio and video tracks."""
        return self._request("GET", f"/Users/{self.user_id}/Items/{item_id}")

    def refresh_item(self, item_id):
        """Ask Jellyfin to look an item (or person) up again with its metadata providers, such
        as TMDB, filling in what's missing. It happens in the background on the server.
        Needs an administrator's account."""
        query = urllib.parse.urlencode({
            "metadataRefreshMode": "FullRefresh",
            "imageRefreshMode": "FullRefresh",
            "replaceAllMetadata": "false",
            "replaceAllImages": "false",
        })
        self._request("POST", f"/Items/{item_id}/Refresh?{query}")

    def get_special_features(self, item_id):
        """The item's extras: behind the scenes, deleted scenes, featurettes and so on."""
        return self._request("GET", f"/Users/{self.user_id}/Items/{item_id}/SpecialFeatures") or []

    def get_local_trailers(self, item_id):
        """Trailer files stored alongside the item (not online trailers)."""
        return self._request("GET", f"/Users/{self.user_id}/Items/{item_id}/LocalTrailers") or []

    def get_similar(self, item_id, limit=16):
        """Titles like this one, from the same libraries, as Jellyfin's "More like this" picks them."""
        query = urllib.parse.urlencode({
            "UserId": self.user_id,
            "Limit": limit,
            "Fields": "Overview",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        })
        return (self._request("GET", f"/Items/{item_id}/Similar?{query}") or {}).get("Items", [])

    def set_played(self, item_id, played):
        """Mark an item (or a whole show) watched or unwatched."""
        method = "POST" if played else "DELETE"
        self._user_item_request(method, "UserPlayedItems", "PlayedItems", item_id)

    def set_favorite(self, item_id, favorite):
        """Add an item to your favourites, or take it out."""
        method = "POST" if favorite else "DELETE"
        self._user_item_request(method, "UserFavoriteItems", "FavoriteItems", item_id)

    # Playlists (Watch later, watch_later.py) ------------------------------------------

    def find_playlist(self, name):
        """The ID of this user's playlist with that name, or None."""
        query = urllib.parse.urlencode({
            "IncludeItemTypes": "Playlist",
            "Recursive": "true",
        })
        items = self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]
        return next((item["Id"] for item in items if item.get("Name") == name), None)

    def create_playlist(self, name):
        """Make a video playlist for this user; returns its ID."""
        body = {"Name": name, "UserId": self.user_id, "MediaType": "Video", "Ids": []}
        return (self._request("POST", "/Playlists", body) or {}).get("Id")

    def get_playlist_items(self, playlist_id):
        """A playlist's titles, in order, each with its PlaylistItemId (to take it out again)."""
        query = urllib.parse.urlencode({
            "UserId": self.user_id,
            "Fields": "Overview,Genres",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
        })
        return (self._request("GET", f"/Playlists/{playlist_id}/Items?{query}") or {}).get("Items", [])

    def add_to_playlist(self, playlist_id, item_id):
        query = urllib.parse.urlencode({"ids": item_id, "userId": self.user_id})
        self._request("POST", f"/Playlists/{playlist_id}/Items?{query}")

    def remove_from_playlist(self, playlist_id, entry_ids):
        """Take titles out of a playlist, by their PlaylistItemIds."""
        query = urllib.parse.urlencode({"entryIds": ",".join(entry_ids)})
        self._request("DELETE", f"/Playlists/{playlist_id}/Items?{query}")

    def get_images(self, item_id):
        """Every image the item has: [{ImageType, ImageIndex, ImageTag, Width, Height}]."""
        return self._request("GET", f"/Items/{item_id}/Images") or []

    def image_url(self, item_id, image_type, tag, max_width=None, max_height=None, index=None,
                  fill=None):
        """Address of an item's image, resized by the server. Images don't need sign-in.

        index: which one, for types an item can have several of (backdrops). Leave it out for the first.
        fill: (width, height) to have the server crop the image to exactly that shape, so a
        rounded mask drawn over it lines up with its corners.
        """
        params = {"tag": tag, "quality": 90}
        if max_width:
            params["maxWidth"] = max_width
        if max_height:
            params["maxHeight"] = max_height
        if fill:
            params["fillWidth"], params["fillHeight"] = fill
        query = urllib.parse.urlencode(params)
        number = f"/{index}" if index else ""
        return f"{self.server_url}/Items/{item_id}/Images/{image_type}{number}?{query}"

    # Playback ---------------------------------------------------------------

    def get_playback_info(self, item_id):
        """The item's media sources (its files) and a play session ID."""
        query = urllib.parse.urlencode({"UserId": self.user_id})
        return self._request("GET", f"/Items/{item_id}/PlaybackInfo?{query}")

    def stream_url(self, item_id, media_source_id, play_session_id, container=None, live_stream_id=None):
        """Address of the original file (or a tuned live channel), sent as-is with no transcoding."""
        extension = f".{container.split(',')[0]}" if container else ""
        params = {
            "static": "true",
            "mediaSourceId": media_source_id,
            "playSessionId": play_session_id,
            "deviceId": self.device_id,
            "api_key": self.token,
        }
        if live_stream_id:
            params["liveStreamId"] = live_stream_id
        query = urllib.parse.urlencode(params)
        return f"{self.server_url}/Videos/{item_id}/stream{extension}?{query}"

    def subtitle_url(self, item_id, media_source_id, stream_index, codec):
        """Address of an external subtitle file, for Kodi to read alongside the video."""
        extension = "ass" if codec in ("ass", "ssa") else "vtt" if codec in ("vtt", "webvtt") else "srt"
        query = urllib.parse.urlencode({"api_key": self.token})
        return (f"{self.server_url}/Videos/{item_id}/{media_source_id}/Subtitles/{stream_index}"
                f"/Stream.{extension}?{query}")

    def report_playback_start(self, item_id, media_source_id, play_session_id, position_ticks):
        body = self._playback_report(item_id, media_source_id, play_session_id, position_ticks)
        self._request("POST", "/Sessions/Playing", body=body)

    def report_playback_progress(self, item_id, media_source_id, play_session_id, position_ticks, is_paused):
        body = self._playback_report(
            item_id, media_source_id, play_session_id, position_ticks, is_paused
        )
        self._request("POST", "/Sessions/Playing/Progress", body=body)

    def report_playback_stopped(self, item_id, media_source_id, play_session_id, position_ticks):
        """Saves the position. The server marks the item watched if it was nearly finished."""
        body = self._playback_report(item_id, media_source_id, play_session_id, position_ticks)
        self._request("POST", "/Sessions/Playing/Stopped", body=body)

    def _get_items(self, parent_id, item_type, sort_by, limit=None, recursive=True, extra=None):
        params = {
            "ParentId": parent_id,
            "Recursive": "true" if recursive else "false",
            "SortBy": sort_by,
            "SortOrder": "Ascending",
            "Fields": "Overview,Genres",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
            **(extra or {}),
        }
        if item_type:
            params["IncludeItemTypes"] = item_type
        if limit:
            params["Limit"] = limit
        query = urllib.parse.urlencode(params)
        return self._request("GET", f"/Users/{self.user_id}/Items?{query}")["Items"]

    def _get_shows_items(self, path, **extra_params):
        params = {
            "UserId": self.user_id,
            "Fields": "Overview",
            "ImageTypeLimit": 1,
            "EnableImageTypes": "Primary,Backdrop,Logo,Thumb",
            **extra_params,
        }
        query = urllib.parse.urlencode(params)
        return self._request("GET", f"{path}?{query}")["Items"]

    def _user_item_request(self, method, path, old_path, item_id):
        """Watched and favourite changes. Jellyfin 10.9 moved these from /Users/{user}/{old_path}
        to /{path}; the old addresses answer 404 on servers that have dropped them."""
        query = urllib.parse.urlencode({"userId": self.user_id})
        try:
            self._request(method, f"/{path}/{item_id}?{query}")
        except JellyfinError as error:
            if "HTTP 404" not in str(error):
                raise
            self._request(method, f"/Users/{self.user_id}/{old_path}/{item_id}")

    @staticmethod
    def _playback_report(item_id, media_source_id, play_session_id, position_ticks, is_paused=False):
        return {
            "ItemId": item_id,
            "MediaSourceId": media_source_id,
            "PlaySessionId": play_session_id,
            "PositionTicks": int(position_ticks),
            "IsPaused": is_paused,
            "CanSeek": True,
            "PlayMethod": "DirectPlay",
        }

    # Live TV ----------------------------------------------------------------

    def get_channels(self):
        """Every Live TV channel, with what's on now."""
        query = urllib.parse.urlencode({
            "UserId": self.user_id,
            "AddCurrentProgram": "true",
            "EnableImageTypes": "Primary",
            "ImageTypeLimit": 1,
            "EnableUserData": "false",
        })
        return self._request("GET", f"/LiveTv/Channels?{query}")["Items"]

    def get_channel(self, channel_id):
        """One Live TV channel, with what's on it now."""
        query = urllib.parse.urlencode({"UserId": self.user_id})
        return self._request("GET", f"/LiveTv/Channels/{channel_id}?{query}")

    def get_upcoming_programs(self, channel_ids, start, end):
        """Guide entries starting between start and end (ISO times), earliest first."""
        body = {
            "UserId": self.user_id,
            "ChannelIds": list(channel_ids),
            "MinStartDate": start,
            "MaxStartDate": end,
            "SortBy": ["StartDate"],
            "EnableImages": False,
            "EnableUserData": False,
        }
        return self._request("POST", "/LiveTv/Programs", body=body)["Items"]

    def open_live_stream(self, channel_id):
        """Ask Jellyfin to tune a channel and relay it. Used when there's no direct stream URL."""
        body = {"UserId": self.user_id, "AutoOpenLiveStream": True}
        return self._request("POST", f"/Items/{channel_id}/PlaybackInfo", body=body)

    def close_live_stream(self, live_stream_id):
        """Release a channel Jellyfin tuned for us."""
        query = urllib.parse.urlencode({"liveStreamId": live_stream_id})
        self._request("POST", f"/LiveStreams/Close?{query}")

    # Internals --------------------------------------------------------------

    def _authorization_header(self):
        fields = [
            f'Client="{CLIENT_NAME}"',
            f'Device="{self.device_name}"',
            f'DeviceId="{self.device_id}"',
            f'Version="{self.version}"',
        ]
        if self.token:
            fields.append(f'Token="{self.token}"')
        return "MediaBrowser " + ", ".join(fields)

    def _request(self, method, path, body=None):
        headers = {
            "Accept": "application/json",
            "Authorization": self._authorization_header(),
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(
            self.server_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                payload = response.read()
        except urllib.error.HTTPError as error:
            if error.code == 401:
                raise AuthenticationFailed("The server rejected the sign-in.") from error
            if error.code == 403:
                raise NotAllowed(f"The server doesn't allow this user to do {path}.") from error
            raise JellyfinError(f"The server returned HTTP {error.code} for {path}.") from error
        except (urllib.error.URLError, OSError) as error:
            raise ServerUnreachable(f"Could not reach {self.server_url}.") from error

        if not payload:
            return None
        try:
            return json.loads(payload)
        except ValueError as error:
            raise JellyfinError(f"{self.server_url} did not answer like a Jellyfin server.") from error


def _plugin_span(marker):
    """Intro Skipper's own marker, as (start, end) in seconds, or None if it isn't usable."""
    if not marker or marker.get("Valid") is False:
        return None
    start = marker.get("Start", marker.get("IntroStart"))
    end = marker.get("End", marker.get("IntroEnd"))
    if start is None or end is None or end <= start:
        return None
    return float(start), float(end)
