# JellyELEC

A Jellyfin-first appliance for CoreELEC, in the spirit of RasPlex. JellyELEC boots straight
into its own full-screen interface and uses Kodi only as the playback engine, so Dolby Vision
(including FEL), HDR and audio passthrough play exactly as they do in CoreELEC.

It's built for the Ugoos AM6B+ on pannal's [p3i](https://github.com/pannal/CoreELEC) CoreELEC
builds, and ships both as a Kodi add-on (`script.jellyelec`) and as a complete image.

**Project page:** [fattykidd.github.io/jellyelec](https://fattykidd.github.io/jellyelec), with a
tour and how to get started.

**Status:** in active development and used daily on one home theatre. Expect changes.

## What it does

### Home
- A library bar across the top, with a pill for each Jellyfin library sized to its name. It
  slides along as you move, and wraps around through the Something to watch, Search and
  Settings buttons.
- A spotlight for whatever is focused: fanart, clear logo, year, rating, runtime, **Ends at**,
  resolution and audio badges, and the plot. While the library bar is focused, it takes turns
  with a few random unwatched titles from the library.
- Live TV's page has a Recent channels row.
- Rows for each library: Continue Watching, Next Up (TV) and Recently Added as landscape cards,
  and a Random row of posters.
- Weather (Open-Meteo) and a clock that follows the regional 12- or 24-hour setting.

### Watch later
- Spot a film you want to see, in a Cinema mode trailer or on its page, and put it on **Watch
  later**: a playlist on your Jellyfin server (so Jellyfin's other apps show it too), shown as
  a row on the home screen until you've watched it.

### HT Black
- A second look, chosen in Settings › This Box › Look, after the black skins of Plex Home
  Theater days, in JellyELEC's colours: big thin lettering, lilac headings, and focus shown as
  a dark fill inside a thin blue ring. Inspired by DeadEyeFlint's Plex Black Edition skin for
  OpenPHT and RasPlex; none of its files are used.
- **Home:** a big menu of the libraries (then Search) over full-screen fanart of titles you
  haven't watched, at random, with the title's poster and details in the corner. OK opens the
  library; Right brings up its rows, starting with the **Spotlight** (that film, with Play and
  Details) and, in a film library, **Need a suggestion?** Left opens a side panel with
  Settings, the **weather** (now, the next hours and the week ahead) and **Help**, which
  explains the keys on every screen, so the screens themselves carry no hints.
- **A library** is a wall of posters beside a panel with the focused title's fanart, genres,
  details and plot; Left opens the filter menu.
- **A film's page** has a strip of round icons down the left (Play, Cinema mode, Trailer,
  Audio and subtitles, Watched, Favourite, Watch later, More) beside its poster, details, cast
  and plot; Right brings up More of, Cast and crew, More like this and Special features.
- **A show** lists its seasons down the left, under its plot, with the season's episodes
  beside them.
- Search, Need a suggestion?, a person's page, Settings and the smaller screens all follow
  the look, and the player controls default to Jellyfin web's style.

### Search
- One search across the whole server, from the search button beside Settings: an a-z keyboard,
  and results in rows (Movies, Shows, Episodes, People, Live TV) that fill in as you type,
  with a slim strip describing the focused result. Recent searches are kept.

### Something to watch
- (In HT Black it's **Need a suggestion?**, at the top of a film library's rows.)
- For when you can't decide: the sparkle button beside Search asks what you're in the mood
  for. Pick any of your library's most common genres, a length (under 1h 40m, 1h 40m to
  2h 10m, or over 2h 10m), an era (1970s and before up to the 2020s) and whether you've seen
  it; a row left alone means anything goes, and a live count shows how many films match.
- **Find three films** shows three that match, at random, with Play and Details; **Three
  more** shows others. **Surprise me** picks from everything you haven't seen.
- Settings › Library › **Something to watch: remember my last choices** (off to start with)
  saves your choices and adds a **Same as last time** button that finds three more with them.

### Library grid
- Every movie or show in a library, A to Z, with the same details as the home spotlight.
- **Left** from the first column opens the filter menu: show all, favourites, continue watching
  or the movie collections; filter by not watched, genre, decade, resolution, studio or
  network, and age rating; sort A to Z, by date added, release date, rating, runtime or at
  random, either way round. The choices show after the library's name.
- Movie collections can be shown once in place of their movies, with artwork borrowed from a
  movie in the collection when Jellyfin has none.

### Detail page
- Fanart, clear logo, Ends at, resolution and audio badges, studio and genre chips, the
  directors, and the plot.
- Pill buttons: Resume or Play, From start, Trailer, Version (for titles with several files),
  **Audio and subtitles**, **Media info**, **Artwork**, and Watched and Favourite toggles that
  save to Jellyfin.
- **Audio and subtitles** picks the tracks Play starts with (Subtitles off first, external
  subtitle files included); a dot on the button shows something other than the defaults is
  picked.
- Rows: Seasons, Cast and crew (round headshots), More like this, and Special features.
- Selecting a studio, genre or director opens every title in your libraries that shares it, as
  in Jellyfin's web app. Selecting someone in **Cast and crew** opens their person card (below).
- **Media info** shows the file and every video, audio and subtitle track, including the Dolby
  Vision profile. **Artwork** browses every poster, backdrop, logo and disc Jellyfin has.

### Person card
- Someone from a title's Cast and crew, or from search: their photo, their part in the title
  you came from, when and where they were born, a short biography, and a row of their titles in
  your library (each opens its page, with Play).
- A QR code for their IMDb page, to read more on your phone.
- **Look up details again** asks Jellyfin to look the person up with its metadata providers,
  for people it has little on (it needs an administrator's account). JellyELEC also asks
  quietly when Jellyfin has nothing at all.
- Where it comes from: Jellyfin first; then TMDB, with your own key (see
  [Cast info and TMDB](#cast-info-and-tmdb)); then Wikipedia for a biography. The card says
  which.
- **Full filmography** (with a TMDB key): everything they've been in, newest first, filtered by
  All, Films, Series or In your library. Titles you have are ticked and open their page, ready
  to play. The rest open a page about them with **Available on**: the streaming services, and
  places to rent or buy, in your country.

### Player
- Direct play only: the original file, streamed from the server with no transcoding. Progress,
  pauses and stops are reported to Jellyfin.
- JellyELEC's own OSD and seek bar: clear logo, badges, progress, chapter name and Ends at, with
  buttons for Chapters, back 10 seconds, Play/Pause, forward 30 seconds, Audio, Subtitles,
  Player info (Kodi's player process info, or signde PPI's overlay when that add-on is
  installed), Sound (with the Sound view on) and Stop.
- Or, in Settings › Picture and Sound › Player controls (and by default with HT Black), the
  OSD in **Jellyfin web's style**: the clear logo and clock along the top, a thin seek bar
  with the chapters marked and the credits in purple, and one row of round buttons (back 30
  and 10, Play/Pause, on 10 and 30, Chapters, Audio, Subtitles, Sound, Player info, Stop), the
  focused one in a dark circle with its icon in blue. Up from the buttons puts focus on the
  seek bar, where Left and Right jump a chapter; a preview of the chapter, its picture from
  Jellyfin, shows there and while seeking. Down from them shows the title's details and plot.
- A **Sound view** during playback, with [Soundstage](https://github.com/fattykidd/soundstage)
  on the server: a room seen from behind the seat, each speaker of the track lit by how loud it
  is, and Atmos and DTS:X objects where the mix puts them, in step with the picture. The blue
  key (or F9, the OSD's Sound button, or `RunScript(script.jellyelec,soundstage)`) opens it as a
  corner panel, then full screen, then closes it. Off until it's turned on in Settings.
- A **media badge card** when a movie or episode starts: the clear logo, then badges for the
  picture and sound (Dolby Vision and HDR in purple, Atmos and DTS:X in blue) and Ends at, once
  the picture has settled. Settings choose how long it waits and how long it stays, or switch
  it to signde PPI's codec logos or off. Settings also installs signde PPI and opens its
  settings.
- Audio and subtitle pickers that use Jellyfin's track names. Back during playback opens the
  chapter list.
- **Up Next** near the end of an episode, with a countdown to the next one (10 to 30 seconds,
  or Off, in Settings), and **Skip intro**. Both use Intro Skipper's markers when the server
  has them.
- The next episode keeps the audio and subtitles the last one played with (same language, and
  forced, hearing impaired or commentary alike), unless that's turned off in Settings.
- **Up Next for films in a collection:** when the credits of a film in a movie collection start,
  the card offers the next film in the collection, in release order, with the same countdown,
  so a marathon carries on by itself. It follows the collection you opened the film from, or
  else the one Jellyfin made from TMDB's. A film you've started resumes where you left it.
  The credits start where Intro Skipper marks them (turn on its scanning of movies), or at a
  chapter named for them; otherwise a set time before the end (Settings › Library › Film
  credits, when not marked; 6 minutes to start with). Turn it off with **Play next film in a
  collection**.

### Cinema mode
- A film's page has a **Cinema mode** button beside Play: a few trailers of other films in your
  libraries (their own trailer files, so each is a film you can watch; ones you haven't seen
  first), each after a **Coming up** card with its poster and a countdown, then your own intro
  clip if you've picked one, an **Our feature presentation** card with the film's logo, and the
  film. On a Coming up card, OK starts the trailer now and Back skips to the feature; while a
  trailer plays, the OSD has **Next trailer** and **Skip to the feature** (Stop also moves on).
- Settings › Cinema mode: how many trailers (1 to 5; 2 to start with), which films' trailers,
  the Coming up card's length (or Off), when the trailer notice comes and how long it stays,
  the Feature presentation card, your own intro clip,
  and whether Play does Cinema mode too for a film started from the beginning.

### Screensaver
- When JellyELEC sits idle (Settings › Screensaver › Start after; 5 minutes to start with),
  films from your whole library, one at a time, cross-fading every 20 seconds (Next film):
  - **Now Showing:** a cinema lobby. The film's poster, a NOW SHOWING sign, its title, year,
    runtime, rating, genres, plot, director and video and audio badges, over its fanart.
  - **Fanart:** its backdrop, full screen and drifting slowly closer, with its logo.
  - **Off:** Kodi's own screensaver, as set in Kodi's settings.
- **While a film is paused** (after 2 minutes to start with): its backdrop, how far in you
  are, the time left and when it would end. **Dim while paused** (10 minutes later to start
  with) fades it almost to black, leaving a dim clock that moves a little every minute so
  nothing stays in one place on the screen.
- Any key wakes it and does nothing else; it closes by itself if something starts playing or
  the film carries on. While it's on, Kodi's own screensaver is held off.
- **Try it now** (Settings › Screensaver) shows it straight away, to see how it looks.

### Live TV
- Channel list with what's on now and next, from Jellyfin's Live TV.
- While a channel plays, the list becomes the guide, with the live picture in a corner.
- Channel up and down, a guide key, and a watchdog that reconnects a stalled channel.
- Pause and rewind (timeshift), Back 30 and Return to live, with the programme on the seek bar.
- **Recent channels** on the home screen's Live TV page: the channels you've watched, with what's
  on them now. OK starts the channel straight away.

### Popups
- JellyELEC's own questions, messages, progress and text viewer, in place of Kodi's dialogs.
  Lists (versions, the power menu and the like) use the same panel as the audio and subtitle
  pickers, and Kodi's notifications are restyled to match. The on-screen keyboard and the file
  browser are still Kodi's.

### Getting around
- The remote's **Home** key (Kodi's context menu key) goes back to the home screen from any of
  JellyELEC's screens, however deep you are. On the home screen itself it goes to the menu.

### Setup and Settings
- **Quick setup:** Dolby Vision, how the box is connected (TV, AV receiver, or receiver and video
  processor), then finding the server on the network and signing in, by Quick Connect code or
  username and password.
- **Custom setup** adds Wi-Fi, the box's name, time zone, SSH, file sharing, Bluetooth and weather.
- Sound and picture are set for the connection: audio passthrough, Dolby Vision mode, LLDV for
  video processors, and p3i's "DV Output Signal Type for Video Processor" (HDR10 4:2:2 12-bit).
- Setup goes one step at a time, with progress dots and "step 3 of 5".
- **Settings** is in sections (Picture and Sound, Library, Cinema mode, Screensaver, Cast Info, Live TV,
  This Box, Network and Sharing, Add-ons and Updates, Account and Power), with the focused
  setting explained below it.
  It covers all of setup, plus installing add-ons (from a zip, or Kodi's repository browser),
  movie collections, how media details show (badges or text), menu sounds, the screensaver, Live
  TV guide options, remote control from other devices (for the Unfolded Circle Kodi
  integration), regional settings, subtitles, updates (JellyELEC and add-ons), power, and Exit
  to Kodi.
- JellyELEC's own screens replace Kodi's for: the network (wired status, automatic or fixed IP
  address, joining Wi-Fi), Bluetooth (untested with a real device so far), the weather's
  location (a town search), installing add-ons from zip files (Downloads, USB drives or anywhere
  on the box), and copying the logs to a USB stick for bug reports.

### Appliance
- Opens when the box starts and reopens if it ever closes. JellyELEC's splash covers every gap,
  so Kodi's own home screen is never seen. Turn off **Start JellyELEC with the box** (Account
  and Power) to have the box start in Kodi instead.
- The box's name is kept across system updates, including on the network (Samba).
- **Check for updates** installs new add-on releases, and downloads system updates (new p3i
  bases) to install at the next restart, with no reflashing.

## Cast info and TMDB

The person card works with what your Jellyfin server knows, plus Wikipedia. Adding your own
key from [The Movie Database (TMDB)](https://www.themoviedb.org) adds:

- a **full filmography** for anyone, with what's in your library ticked;
- biographies, birth details and photos for everyone, including people Jellyfin knows little about;
- **where to watch** titles you don't have, from JustWatch through TMDB.

**It's free for personal use.** TMDB's API is free for personal, non-commercial use, as long
as TMDB is credited (JellyELEC does that wherever TMDB's data shows). Each household uses its
own key: JellyELEC doesn't come with one, so no one else's use can get it switched off. It's
for watching your own collection at home; using it for a business needs TMDB's commercial
terms.

### Getting a key

1. Sign up at [themoviedb.org](https://www.themoviedb.org/signup). It's free.
2. In your account's **Settings**, open **API**, ask for a **Developer** key, and accept the
   terms. For the application details, saying it's for JellyELEC, a personal media player,
   is enough.
3. Copy the **API Read Access Token** (the long one) or the **API Key** (32 characters).

### Putting it in

In JellyELEC, go to **Settings › Cast Info › TMDB key**. The screen shows two QR codes:

- the first opens TMDB's sign-up page on your phone, for steps 1 to 3;
- the second opens a small page that the box serves on your home network. Paste the key there
  and press **Send to the TV**.

Or choose **Type it instead** and type it with the remote (the shorter API Key is easier).
Either way, JellyELEC checks the key with TMDB before keeping it. The phone page only works
while that screen is open, and its address has a random part, so only someone who can see
your TV can use it. **Remove the key** takes it out again.

### The other Cast Info settings

- **Biographies from Wikipedia** (on by default): when neither Jellyfin nor TMDB has a
  biography, the card shows the opening of the person's Wikipedia article, credited.
- **Where to watch**: the country for **Available on**. Automatic follows the box's Region
  (This Box › Region).

## Running on other boxes

The image is built for the Ugoos AM6B+, but the add-on installs on any Kodi 21 (Omega). How
much of it works depends on how close the box is to that one:

| | Any Kodi 21 (PC, Android, other boxes) | CoreELEC or LibreELEC | Amlogic box (AM6B+, AM9 and others) | JellyELEC image |
|---|:-:|:-:|:-:|:-:|
| Signing in, Home, libraries, search, info screens, TV shows, Live TV | ✓ | ✓ | ✓ | ✓ |
| Playback, Up Next, Skip intro, chapters | ✓ | ✓ | ✓ | ✓ |
| Network, Wi-Fi, Bluetooth, SSH, file sharing, restart, logs to USB | | ✓ | ✓ | ✓ |
| Dolby Vision and audio output setup | | | ✓ | ✓ |
| JellyELEC's player screens, notifications, busy spinner and fonts | | | | ✓ |

The last row comes from patching the skin, which JellyELEC can only do to a skin installed in
Kodi's add-on folder. On a stock CoreELEC, Estuary is part of the read-only system, so Kodi's own
player screens, notifications and spinner show, and JellyELEC's screens use Kodi's fallback
font, so text sizes and spacing look off.

Reports from other boxes are welcome: open an issue with the box, the CoreELEC or Kodi version,
and the logs (Settings › This Box › Copy logs to USB).

## Repository

| Folder | What's in it |
|---|---|
| `script.jellyelec/` | The Kodi add-on. |
| `script.jellyelec/resources/skin_patch/` | Files JellyELEC puts into the Kodi skin: the startup screen, the OSD and seek bar, and fonts. |
| `docs/` | The project page, published with GitHub Pages (Settings › Pages: branch `main`, folder `/docs`). Its tour pictures go in `docs/assets/`. |
| `image/` | Builds JellyELEC images and update tars from p3i releases. See [image/README.md](image/README.md). |
| `tools/` | `build.py` (the add-on zip), `release.sh` (publish a release), `make_textures.py` (the interface's shapes and icons), `p3i_base.py` (track p3i releases). |
| `.github/workflows/` | `watch-p3i.yml` opens a pull request when pannal publishes a new p3i release; `publish-image.yml` builds and publishes an image. |

## Building and releasing

- **Add-on zip:** `python3 tools/build.py` writes `dist/script.jellyelec-<version>.zip`. Install it
  on a box with Kodi's "Install from zip file".
- **Release:** bump the version in `script.jellyelec/addon.xml`, commit and push, then run
  `bash tools/release.sh`. Boxes pick it up through Settings > Check for updates.
- **Image:** see [image/README.md](image/README.md).

## Credits

- [Jellyfin](https://jellyfin.org), the media server JellyELEC is a client for.
- [Kodi](https://kodi.tv) and [CoreELEC](https://coreelec.org), which do the playing.
- pannal's [p3i](https://github.com/pannal/CoreELEC) CoreELEC builds, which JellyELEC images are
  built on.
- [Inter](https://rsms.me/inter/) and [Outfit](https://github.com/Outfitio/Outfit-Fonts), under
  the SIL Open Font License (licences in `script.jellyelec/resources/skin_patch/fonts/`).
- Weather from [Open-Meteo](https://open-meteo.com) through Kodi's Open-Meteo weather add-on.
- Cast info from [TMDB](https://www.themoviedb.org), with each user's own key. This product
  uses the TMDB API but is not endorsed or certified by TMDB. Where to watch is from
  [JustWatch](https://www.justwatch.com), through TMDB.
- Biographies from [Wikipedia](https://www.wikipedia.org), under
  [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/).
- JellyELEC's QR codes follow the layout of Project Nayuki's
  [QR Code generator library](https://www.nayuki.io/page/qr-code-generator-library) (MIT).

## License

GPL-2.0-or-later. See [LICENSE](LICENSE).
