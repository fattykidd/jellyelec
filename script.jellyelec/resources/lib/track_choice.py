"""Which audio track and subtitles a title plays with: chosen before playing, from the detail
page's Audio and subtitles button, and carried on to the next episode.

Chosen before playing: the button opens a menu with the audio and subtitles picked (or Default),
each opening a picker like the OSD's; Subtitles off is first. A pick lasts until the title's
detail page closes. Once playback starts, Kodi is switched to the picked tracks.

Carried on: while an episode plays, what's playing (as Kodi describes it: language, forced,
hearing impaired, commentary) is noted. If Up Next starts the next episode, and the Keep track
choices for the next episode setting is on, the next episode switches to its tracks that match,
when it has them.

Jellyfin and Kodi list a file's embedded tracks in the same order, so the nth audio track in
one is the nth in the other. Jellyfin's external subtitles aren't in the file: one chosen here is
fetched from Jellyfin and added to Kodi's list, after the embedded ones.
"""

import xbmcaddon

from resources.lib import picker
from resources.lib.jsonrpc import JsonRpcError, call
from resources.lib.kodi import log

AUDIO = "Audio"
SUBTITLE = "Subtitle"
OFF = -1  # the "Subtitles off" choice
KEEP_SETTING = "keep_track_choices"
# External subtitles Jellyfin can send as a file Kodi reads.
TEXT_SUBTITLES = ("srt", "subrip", "ass", "ssa", "vtt", "webvtt")

_choices = {}  # item ID -> {AUDIO: stream index, SUBTITLE: stream index or OFF}


# Chosen before playing ----------------------------------------------------------------

def has_choice(source):
    """Whether there's anything to choose: more than one audio track, or any subtitles."""
    audio = [stream for stream in (source or {}).get("MediaStreams") or [] if stream.get("Type") == AUDIO]
    return len(audio) > 1 or bool(_choosable_subtitles(source))


def is_changed(item_id):
    """Whether anything other than the defaults is picked for a title."""
    return bool(_choices.get(item_id))


def choose_tracks(item_id, source):
    """The Audio and subtitles menu: what's picked for each (or Default), opening a picker for
    either, and Back to the defaults once something is picked. Returns when Back is pressed."""
    position = 0
    while True:
        options = [("Audio", _picked_name(item_id, source, AUDIO)),
                   ("Subtitles", _picked_name(item_id, source, SUBTITLE))]
        if is_changed(item_id):
            options.append(("Back to the defaults", ""))
        position = picker.choose("Audio and subtitles", options, focus=position)
        if position is None:
            return
        if position == 0:
            _choose_audio(item_id, source)
        elif position == 1:
            _choose_subtitles(item_id, source)
        else:
            forget(item_id)
            position = 0


def _choose_audio(item_id, source):
    streams = [stream for stream in source.get("MediaStreams") or [] if stream.get("Type") == AUDIO]
    current = chosen(item_id, AUDIO)
    indexes = [stream.get("Index") for stream in streams]
    choice = picker.choose("Audio", [_track_option(stream) for stream in streams],
                           indexes.index(current) if current in indexes else -1)
    if choice is not None:
        _choices.setdefault(item_id, {})[AUDIO] = indexes[choice]


def _choose_subtitles(item_id, source):
    streams = _choosable_subtitles(source)
    current = chosen(item_id, SUBTITLE)
    indexes = [OFF] + [stream.get("Index") for stream in streams]
    options = [("Off", "")] + [_track_option(stream) for stream in streams]
    choice = picker.choose("Subtitles", options, indexes.index(current) if current in indexes else -1)
    if choice is not None:
        _choices.setdefault(item_id, {})[SUBTITLE] = indexes[choice]


def _choosable_subtitles(source):
    return [stream for stream in (source or {}).get("MediaStreams") or []
            if stream.get("Type") == SUBTITLE and selectable(stream)]


def _picked_name(item_id, source, kind):
    index = chosen(item_id, kind)
    if index is None:
        return "Default"
    if index == OFF:
        return "Off"
    stream = _stream(source, index)
    if stream is None:
        return "Default"
    label, detail = _track_option(stream)
    return f"{label}  ·  {detail}" if detail else label


def _track_option(stream):
    """(label, second line) for a track: ("English", "Dolby TrueHD + Dolby Atmos 7.1 · Default"),
    from Jellyfin's display title, "English - Dolby TrueHD + Dolby Atmos 7.1 - Default"."""
    parts = [part.strip() for part in (stream.get("DisplayTitle") or "").split(" - ") if part.strip()]
    if stream.get("IsExternal"):
        parts.append("External")
    if not parts:
        parts = [stream.get("Language") or f"Track {stream.get('Index')}"]
    return parts[0], "  ·  ".join(parts[1:])


def playing_name(item_id, source, kind):
    """The track a title will play with, for a detail page: the one picked, or the default.
    "English (Dolby TrueHD 7.1)"; for subtitles, "None" when none will show."""
    streams = [stream for stream in (source or {}).get("MediaStreams") or [] if stream.get("Type") == kind]
    index = chosen(item_id, kind)
    if index == OFF:
        return "None"
    if index is not None:
        stream = _stream(source, index)
    else:
        stream = next((stream for stream in streams if stream.get("IsDefault")), None)
        if stream is None and kind == AUDIO and streams:
            stream = streams[0]
    if stream is None:
        return "None" if kind == SUBTITLE else ""
    label, detail = _track_option(stream)
    detail = "  ·  ".join(part for part in detail.split("  ·  ") if part and part != "Default")
    return f"{label} ({detail})" if detail else label


def chosen(item_id, kind):
    """The stream index chosen for a title, OFF, or None if nothing was chosen."""
    return _choices.get(item_id, {}).get(kind)


def forget(item_id):
    _choices.pop(item_id, None)


def selectable(stream):
    """Whether a track can be chosen: any audio track, and any subtitles except external ones
    Kodi can't read from Jellyfin (pictures, such as an external PGS file)."""
    if stream.get("Type") == AUDIO:
        return True
    if stream.get("Type") != SUBTITLE:
        return False
    return not stream.get("IsExternal") or (stream.get("Codec") or "").lower() in TEXT_SUBTITLES


def external_subtitle(item_id, source):
    """The external subtitle chosen for a title, as its Jellyfin stream, or None."""
    index = chosen(item_id, SUBTITLE)
    stream = _stream(source, index)
    return stream if stream is not None and stream.get("IsExternal") else None


def apply(item_id, source):
    """Switch what's playing to the tracks chosen for it, if any were."""
    picked = _choices.get(item_id)
    if not picked:
        return
    player_id = _video_player()
    if player_id is None:
        return
    try:
        properties = call("Player.GetProperties", playerid=player_id,
                          properties=["audiostreams", "subtitles"])
    except JsonRpcError as error:
        log(f"Couldn't read the tracks to switch to: {error}")
        return

    if AUDIO in picked:
        position = _embedded_position(source, AUDIO, picked[AUDIO])
        streams = properties.get("audiostreams") or []
        if position is not None and position < len(streams):
            _call("Player.SetAudioStream", playerid=player_id, stream=streams[position]["index"])
            log(f"Audio track chosen before playing: {position + 1} of {len(streams)}.")

    if SUBTITLE in picked:
        streams = properties.get("subtitles") or []
        if picked[SUBTITLE] == OFF:
            _call("Player.SetSubtitle", playerid=player_id, subtitle="off")
            log("Subtitles chosen before playing: off.")
            return
        stream = _stream(source, picked[SUBTITLE])
        if stream is None:
            return
        if stream.get("IsExternal"):
            # Added to Kodi's list after the file's own subtitles.
            position = len(_embedded(source, SUBTITLE))
        else:
            position = _embedded_position(source, SUBTITLE, picked[SUBTITLE])
        if position is not None and position < len(streams):
            _call("Player.SetSubtitle", playerid=player_id, subtitle=streams[position]["index"], enable=True)
            log(f"Subtitles chosen before playing: {position + 1} of {len(streams)}.")


# Carried on to the next episode --------------------------------------------------------

def keep_for_next_episode():
    return xbmcaddon.Addon().getSettingBool(KEEP_SETTING)


def toggle_keep():
    addon = xbmcaddon.Addon()
    addon.setSettingBool(KEEP_SETTING, not addon.getSettingBool(KEEP_SETTING))


def playing_tracks():
    """What's playing, to carry on: {"audio": Kodi's audio stream, "subtitle": Kodi's subtitle
    stream, or None when subtitles are off}. None if nothing is playing."""
    player_id = _video_player()
    if player_id is None:
        return None
    try:
        properties = call("Player.GetProperties", playerid=player_id,
                          properties=["currentaudiostream", "currentsubtitle", "subtitleenabled"])
    except JsonRpcError:
        return None
    subtitle = properties.get("currentsubtitle") if properties.get("subtitleenabled") else None
    return {"audio": properties.get("currentaudiostream") or {}, "subtitle": subtitle or None}


def carry_on(previous):
    """Switch what's playing (the next episode) to tracks like previous (playing_tracks() of
    the episode before), where it has them."""
    player_id = _video_player()
    if player_id is None or not previous:
        return
    try:
        properties = call("Player.GetProperties", playerid=player_id,
                          properties=["audiostreams", "currentaudiostream", "subtitles", "currentsubtitle",
                                      "subtitleenabled"])
    except JsonRpcError as error:
        log(f"Couldn't read the tracks to carry on to: {error}")
        return

    audio = _best_match(previous["audio"], properties.get("audiostreams") or [])
    current_audio = (properties.get("currentaudiostream") or {}).get("index")
    if audio is not None and audio["index"] != current_audio:
        _call("Player.SetAudioStream", playerid=player_id, stream=audio["index"])
        log(f"Audio carried on from the last episode: {audio.get('language') or audio.get('name')}.")

    if previous["subtitle"] is None:
        if properties.get("subtitleenabled"):
            _call("Player.SetSubtitle", playerid=player_id, subtitle="off")
            log("Subtitles carried on from the last episode: off.")
        return
    subtitle = _best_match(previous["subtitle"], properties.get("subtitles") or [])
    current_subtitle = (properties.get("currentsubtitle") or {}).get("index")
    if subtitle is not None and not (subtitle["index"] == current_subtitle
                                     and properties.get("subtitleenabled")):
        _call("Player.SetSubtitle", playerid=player_id, subtitle=subtitle["index"], enable=True)
        name = subtitle.get("language") or subtitle.get("name")
        log(f"Subtitles carried on from the last episode: {name}.")


def _best_match(previous, streams):
    """The stream most like previous: same language first, then the same kind (forced, hearing
    impaired, commentary). None if none is in the same language."""
    language = (previous.get("language") or "").lower()
    same_language = [stream for stream in streams if (stream.get("language") or "").lower() == language]
    if not language or not same_language:
        return None

    def likeness(stream):
        return sum((
            stream.get("isforced", False) == previous.get("isforced", False),
            stream.get("isimpaired", False) == previous.get("isimpaired", False),
            _is_commentary(stream) == _is_commentary(previous),
            (stream.get("codec") or "") == (previous.get("codec") or ""),
        ))

    return max(same_language, key=likeness)


def _is_commentary(stream):
    return "comment" in (stream.get("name") or "").lower()


# Helpers ----------------------------------------------------------------------------------

def _stream(source, index):
    if index is None or index == OFF:
        return None
    streams = (source or {}).get("MediaStreams") or []
    return next((stream for stream in streams if stream.get("Index") == index), None)


def _embedded(source, kind):
    return [stream for stream in (source or {}).get("MediaStreams") or []
            if stream.get("Type") == kind and not stream.get("IsExternal")]


def _embedded_position(source, kind, index):
    """Where a track is among the file's own tracks of its kind (0 for the first), or None."""
    indexes = [stream.get("Index") for stream in _embedded(source, kind)]
    return indexes.index(index) if index in indexes else None


def _video_player():
    try:
        players = call("Player.GetActivePlayers") or []
    except JsonRpcError:
        return None
    return next((player["playerid"] for player in players if player.get("type") == "video"), None)


def _call(method, **params):
    try:
        call(method, **params)
    except JsonRpcError as error:
        log(f"Couldn't switch tracks: {error}")
