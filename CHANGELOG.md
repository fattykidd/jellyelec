# Changelog

Every add-on version is listed from 0.0.77 on. Earlier versions are summarised by area.

## 0.2.0
Everything from 0.1.75 to 0.1.118, the biggest update yet. In short:
- **HT Black**, a second look (Settings › This Box › Look) after the black skins of Plex Home
  Theater days: a big menu of the libraries over full-screen fanart, rows with a Spotlight,
  a side panel with Settings, the weather and Help, a poster wall for each library, a film's
  page with round icons and More of, Cast and crew and More like this, a show's seasons and
  episodes, and its own Search, Need a suggestion?, Settings and smaller screens.
- **Player controls in Jellyfin web's style** (the default with HT Black): clear logo and
  clock, a thin seek bar with chapter ticks, the credits in purple and chapter pictures, one
  row of round buttons, and the plot a press down.
- **Cinema mode**: trailers of your other films before the feature, with Coming up and
  Feature presentation cards and your own intro clip.
- **Watch later**: put a film by from its page or while its trailer plays in Cinema mode. It's a
  playlist on your Jellyfin server and a row on the home screen until you've seen it.
- **A filter menu** in each library: what to show, filters and sort order.
- **Weather**: a forecast screen, from HT Black's side panel.
- **Home key**: back to the home screen from anywhere.
- **Menu sounds** setting, and fixes throughout: focus coming back where you left it, the
  spotlight showing more than a handful of titles, and the screensaver after a long film.
- The image carries T5a (Kodi 21 on pannal's p3i CoreELEC). The player screens' changes
  (the OSD, seek bar and Sound view) come with the image.

## 0.1.118
- HT Black home: back from a film whose row has emptied (the last one in Watch later, marked
  watched; or the last in Continue watching, finished) lands on the next row down, or the
  one above, or the Spotlight, rather than the menu.

## 0.1.117
- Watch later on the home screen shows its focus ring when it has focus. Its ring was tied
  to Recently added's, so it lit up on the wrong row.
- The chapter preview above the seek bar: Jellyfin now crops each chapter's picture to the
  card's 16:9, so the rounded corners fall on the picture (they were cut off, leaving square
  corners and a dark line along the top).
- HT Black's show page: the number of seasons has a line of its own under the years, rating
  and score, which ran out of room and ended in "…".
- HT Black drops its last hints: "RIGHT Cast, more like this and extras" and "BACK Back to
  the icons" on a title's page, and "RIGHT or BACK to close" in the side panel. Help covers them.

## 0.1.116
- The Sound view drops its "Sound" heading: the format (Dolby TrueHD Atmos · 7.1) is the
  heading now, at the top left.

## 0.1.115
- The project page has an HT Black tour, with screenshots of the menu, the rows, a film's
  page and its rows, a show, the player controls, the start card and the Sound view.

## 0.1.114
- Jellyfin web style OSD: the Cinema mode buttons (Watch later, Next trailer, Skip to the
  feature) take the dark focus with a blue ring; the JellyELEC style keeps its own.
- The image now copies every texture the player screens use into the skin: the OSD's About
  panel, the chapter preview's rounded corners and the Cinema mode buttons' focus were
  missing.
- Skin patching at startup skips a copy of the skin in Kodi's add-on folder that's older than
  the system's: Kodi ignores it (a newer image brought a newer skin), so patching it changed
  nothing, though the log said it had. Player screen changes reach a box with such a skin only
  through an image.

## 0.1.113
- Watch later (mockups 11a, 11b), in both looks: a list of films to see, kept on the Jellyfin
  server as a playlist called Watch later, so it's in Jellyfin's other apps too.
  - Cinema mode: while a trailer plays, the OSD's Watch later puts that trailer's film on the
    list, and the trailer plays on; a note says so. The OSD's Cinema mode line now names the
    film whose trailer it is.
  - A film's page: a Watch later toggle (a bookmark) beside Favourite.
  - The home screen: a Watch later row in film libraries, after Continue watching.
  - A film leaves the list by itself once it's been watched.

## 0.1.112
- HT Black's focus also on Settings' rows (their purple ring becomes the dark focus with a
  blue ring) and on the screens Settings opens: the file browser, network, Bluetooth, Quick
  Connect and the TMDb ones.
- A "Build a test image" workflow (Actions tab): builds the image from any branch and keeps it
  under the run's Artifacts, without releasing it, so a build can be tried on a box first.

## 0.1.111
- HT Black's focus on the smaller screens: a cast member's page and filmography, Settings,
  the Yes/No questions, progress, chapters, media info, artwork, the on-screen keyboard, Up
  Next (episodes and films) and Skip intro. Buttons and focused rows take the dark fill with
  a thin blue ring and blue text, and focus rings on posters and photos turn blue. They're
  copies of Classic's with only that changed (tools/htblack_xml.py, ht_restyle()), so they
  keep up with Classic's.

## 0.1.110
- HT Black: Weather in the side panel opens the forecast (mockup 10). Down the left, the
  place, a big temperature with its icon, the conditions, and feels like, wind, humidity,
  sunrise and sunset; beside them the next eight hours, and the week with each day's low and
  high and a blue-to-lilac bar for its range. It reads what Kodi's weather add-on fetched,
  leaving off whatever that add-on doesn't give. Back or Home closes it.
- New font JE_LightHuge (Inter Light, 110) for the temperature; until the skin has it, Kodi
  draws the number smaller.

## 0.1.109
- The remote's Home key goes back to the home screen from any of JellyELEC's screens (a show's
  episodes, a film's page, a person, search, a library, the guide, Settings, Help), closing
  them all on the way, and lands on the menu at the library you were in. On the home screen it
  puts the side panel or rows away. Home reaches JellyELEC as Kodi's context menu key, which
  on the home screen used to ask about signing out: that's in Settings. During playback Home is
  left alone. Help lists it.

## 0.1.108
- HT Black: Need a suggestion? in HT Black's style, restyled from Classic's Something to watch.
  The choices take the dark focus with a ring that's blue, or lilac once the choice is picked;
  Find three films, Play, Details and the rest take the dark focus with a blue ring; the rows'
  names are grey capitals, and the key hints are gone (Help explains them).

## 0.1.107
- HT Black: Search in HT Black's style (mockups 9a, 9b). The keys, Space, Delete and Clear
  and the recent searches take the dark focus with a blue ring; what's typed sits in a dark
  field; the result rows have lilac capital headings and blue focus rings. It works as
  Classic's does (Back from the results to the keyboard, then a letter at a time).

## 0.1.106
- HT Black: a show's seasons and episodes (mockups 8a and 8b). Down the left, the show's name,
  years, rating, stars and number of seasons, its plot (scrolling when long) and its seasons,
  as the home menu. Beside them, the season's episodes, each with its picture, number and
  name, length and progress (a purple bar, or a check once watched), under the season's name,
  episode count and how many are watched and to go. The focused episode shows its details
  with Ends at and its plot. Right to the episodes, Left or Back to the seasons; OK opens an
  episode's page and Play plays it.

## 0.1.105
- HT Black menu: Search's focus bar had a small stray mark at its rounded end. The smaller
  entries' bar now has a texture made for its height.

## 0.1.104
- HT Black: after Back from the rows to the menu, one Left opens the side panel; it took
  two, as the screen still thought focus had come from a row.

## 0.1.103
- HT Black: after Back from a title opened in a row, Right carries on along the row; it
  jumped up to the Spotlight, taking the key for Right from the menu. Right from the menu
  to the Spotlight is now the menu's alone (htblack-home.xml).

## 0.1.102
- HT Black: Back from a title opened from any of the rows (Random, Recently added and the
  rest) returns to that poster in its row, with the rows showing, rather than to the menu
  over that title's fanart.

## 0.1.101
- HT Black: Back from Need a suggestion? returns to it in the rows, rather than to the menu
  (the button only shows with the rows, so the rows come back first).
- Right from a library always lands on the Spotlight: the menu itself now says where Right
  goes, rather than leaving it to the rows, which remembered Continue watching after Back.

## 0.1.100
- HT Black Spotlight row:
  - Left on Play and Right on Details step through the spotlight's films; they only went
    round between the two buttons.
  - Right from a library lands on the Spotlight's Play, not Continue watching.
  - Back from the film, its details or Need a suggestion? returns to the button you used,
    rather than to the menu.
  - Taller, with a bigger poster and room for four lines of plot, which scroll slowly when
    there's more. Continue watching sits below it, where Recently added was, and the
    focused poster's details moved down to match.
  - The Play and Details pills were cut off at the bottom.

## 0.1.99
- HT Black home, tidied (mockups 7a to 7e):
  - The menu is your libraries and Search. Left opens a side panel with Settings, the
    weather (its icon and the temperature now) and Help; Right or Back closes it.
  - Help: what each key does, screen by screen (Home, Library rows, A library, A film's
    page, Playing, Need a suggestion?), so the screens carry no hints: the menu's key hint,
    PLAY to watch and BACK Menu are gone.
  - The rows start with the Spotlight: the film the fanart was showing, with its poster,
    details and plot, and Play and Details. Left on Play and Right on Details step through
    the spotlight's films. Up from Continue watching reaches it.
  - Need a suggestion? (Something to watch, renamed) sits top right of a film library's
    rows, Up from the Spotlight, in place of the menu entry.

## 0.1.98
- Jellyfin web style OSD: the buttons are one unbroken row from the left (−30, −10,
  Play/Pause, +10, +30, Chapters, Audio, Subtitles, Sound, Player info, Stop), with Ends at
  at the right end. Kodi wouldn't move focus across the gap between the two halves, however
  it was bridged, so Right and Left now go straight along.
- HT Black: Left from a row's first title goes round to its last (as Right from the last goes
  round to the first), on the home screen and the film page. Back is the way out: to the menu,
  or to the film page's icons. The hints say BACK.

## 0.1.97
- Jellyfin web style OSD:
  - Right from +30 reaches Chapters (or Audio), and Left from there comes back: the gap
    between the halves passes focus across, as Kodi wouldn't move over it on its own.
  - Down from the buttons shows About: the title, year, rating, runtime and genres, and the
    plot (scrolling when long). Up or Down goes back to the buttons.
- Both OSD styles: Back from the Chapters, Audio or Subtitles panel opened from the OSD comes
  back to the OSD, on the button that opened it, rather than out to the picture (after a
  chapter jump it stays on the picture). Back while Player info's stats show hides them,
  leaving the OSD open.
- Screensaver: stopping a film that had played longer than the screensaver's wait went
  straight into the screensaver, as Kodi counted the whole film as idle time. Idle now starts
  once nothing is playing.

## 0.1.96
- HT Black takes the Jellyfin web style OSD's focus: a dark fill inside a thin blue ring,
  with the icon or name in blue, in place of solid blue. On the film page's round icons and
  MORE OF pills, the pop-up lists (pickers) and the filter menu. Posters and cast photos keep
  their blue rings; Classic is unchanged.
- The HT Black home menu's highlight takes it too (mockup 1d): a dark bar running in from the
  left edge, rounded at its end, with the library's name in blue.
- Jellyfin web style OSD: the buttons are one row again, with a spacer keeping the right-hand
  ones at the right edge, as Right couldn't reach them across two rows. The help text over the
  seek bar is gone (it sat where the chapter preview shows); the glow says it has focus.

## 0.1.95
- Jellyfin web style OSD:
  - The clear logo along the top in place of the title (the title when there's no logo).
  - Up from the buttons puts focus on the seek bar, which glows: Left and Right jump a
    chapter back or on, with the chapter preview showing. Up again reaches Skip intro or the
    Cinema mode buttons.
  - The skip buttons are now back 30, back 10, Play/Pause, on 10 and on 30 (the previous and
    next chapter buttons went, as the seek bar does that now).
  - Right from the left-hand buttons reaches the right-hand ones (Chapters, Audio and the
    rest), which it couldn't before.
- The paused-film screensaver closes the OSD when it starts, so the two don't overlap.

## 0.1.94
- Player controls in Jellyfin web's style (Settings › Picture and Sound › Player controls:
  Match the look, JellyELEC or Jellyfin web; Match the look gives HT Black the web style).
  The title and clock along the top; a thin seek bar with the time and length either side,
  the chapters marked on it and the credits in purple; while seeking, a card above the bar
  with the chapter's picture from Jellyfin, its name and the time. Round buttons along the
  bottom: back 10 seconds, previous chapter, Play/Pause, next chapter, forward 30 seconds
  and Ends at on the left; Chapters, Audio, Subtitles, Sound, Player info and Stop on the
  right. The focused one sits in a dark circle, its icon blue. Live TV keeps the JellyELEC
  style. The OSD is part of the skin, so this needs the next JellyELEC image.
- The Cinema mode buttons on the OSD are now part of tools/osd_xml.py, so regenerating the
  OSD keeps them.

## 0.1.93
- HT Black film page: Back from a person card, another title, a season or a MORE OF list
  returns to the card or chip you picked, rather than to the icons.

## 0.1.92
- HT Black film page: Right from the icons sometimes brought up the rows without moving focus
  to them (a second press was needed), and Back from a row sometimes left focus behind. Focus
  is now checked until it lands, and the view follows wherever focus is. The tooltip no longer
  shows over the rows.

## 0.1.91
- HT Black film page (also shows and episodes): a strip of round icons down the left (Play,
  Cinema mode, Trailer, Audio and subtitles, Watched, Favourite, More), with the focused one's
  name in a tooltip beside it. More holds From start, Version, Media info and Artwork.
- Beside the large poster: the title and year, genres, rating, runtime with Ends at and the
  studio, then Director, Writer, the audio and subtitles that will play, the cast and the plot
  (scrolling when long), with the resolution and audio at the bottom.
- Right from the icons brings up MORE OF (genres, studio and directors, each opening their
  titles), then Seasons, Cast and crew, More like this and Special features. Left or Back
  returns to the icons.

## 0.1.90
- HT Black library: a plot too long for the panel scrolls up slowly after six seconds on the
  title, waits at the end and starts again from the top. Plots that fit stay still.

## 0.1.89
- HT Black library: Ends at has its own line under the details, rather than wrapping onto a
  second line that was cut off.

## 0.1.88
- HT Black library: a wall of posters (six across, a blue ring on focus) beside a panel with
  the focused title's fanart, name, genres, details with Ends at, plot and its resolution and
  audio. The top line shows the library, the filters in effect, and where you are in it; Left
  opens the filter menu, as in Classic.
- Libraries now fetch each title's genres.

## 0.1.87
- Home (both looks): the spotlight went round the same handful of titles. Once it has shown
  them all, it fetches a fresh random few from the library.
- HT Black home: the corner shows the title's poster beside its name, details and PLAY line,
  in place of NOT SEEN YET.

## 0.1.86
- HT Black home: the fanart takes turns with random titles from the focused library that you
  haven't watched (NOT SEEN YET), as Classic's spotlight does, rather than always starting
  from the newest addition. Recently added stays in the rows, on Right.

## 0.1.85
- HT Black home: Left from the first title of a row didn't go back to the menu (Back did). The
  menu was hidden while the rows showed, and Kodi can't move focus to a hidden list; it's
  faded out instead now, so Left reaches it.

## 0.1.84
- Home (both looks): a title in Continue watching, Next up or Recently added with no landscape
  picture or backdrop showed an empty card. It shows its poster, whole, on a dark card now.
- HT Black home: the ◀ before Back to the menu showed as an empty box; it reads LEFT now.

## 0.1.83
- HT Black home: the ▶ in the hints showed as an empty box (Inter Light has no such sign);
  they read RIGHT and PLAY now. A shade at the top and bottom of the fanart keeps the hints and
  the corner's title readable over bright pictures, and a recently added season reads as its
  show and season ("Clone High · Season 1") rather than just "Season 1".

## 0.1.82
- **HT Black, a second look** (Settings › This Box › Look), starting with its home screen: a
  big menu of your libraries, then Something to watch, Search and Settings, over full-screen
  fanart of the focused library's recently added titles, which take turns. The title shown
  sits in the corner: Play plays it. OK opens the library (the guide, for Live TV); Right
  brings up its rows (Continue watching, Next up, Recently added and more; Recent channels for
  Live TV) with the focused title's details, and Left goes back to the menu. Changing the
  look reopens the home screen in it. Other screens show in Classic's look until HT Black has
  its own.
- HT Black's screens sit beside Classic's as htblack-*.xml (generated by
  tools/htblack_xml.py) and share its textures; kodi.screen() picks the look's version of a
  screen when there is one.
- New fonts for HT Black's thin lettering (Inter Light): they reach the skin the next time the
  box starts (or with the next image); until then Kodi uses its own font in their place.

## 0.1.81
- Cinema mode's trailer notice ran onto a second line, past the bottom of the notification.
  It's shorter now: Press OK to skip ahead (the OSD opens on Skip to the feature, beside Next
  trailer).

## 0.1.80
- Cinema mode's trailer notice came as the trailer started, and was often over before a
  projector had shown the picture after switching to the trailer's format. Settings › Cinema
  mode now has **Trailer notice** (when it comes: as the trailer starts, or 2 to 15 seconds in,
  or Off; 6 seconds to start with) and **Trailer notice stays** (5 to 20 seconds; 10 to start).

## 0.1.79
- Cinema mode: Next trailer and Skip to the feature were easy to miss. Each trailer now starts
  with a notice in the corner for a few seconds (Cinema mode · Trailer 1 of 2: press OK for
  Next trailer or Skip to the feature), and in images from the next one, OK during a trailer
  opens the OSD on Skip to the feature.

## 0.1.78
- The filter menu's rows and panel were drawn with the pill shape squeezed to fit, which
  pinched their ends. They're boxes with gently rounded corners now (a new texture,
  jellyelec-box.png), and the hint at the bottom is short enough to fit.

## 0.1.77
- **Filter menu in a library.** Left from the first column of a movie or TV library opens a
  panel: what to show (all, favourites, continue watching, or the movie collections), filters
  (not watched, genre, decade, resolution, studio or network, age rating) and the sort order
  (A to Z, date added, release date, rating, runtime or random, either way round). The grid
  reloads with them when the menu closes, the choices show after the library's name, and each
  library keeps its own until JellyELEC closes.
- Groundwork for a second look, HT Black: each screen opens from the chosen look's folder
  when it has that screen, and from Classic's otherwise. Nothing changes yet.

## 0.1.76
- A film's page: Cinema mode couldn't be reached; moving along the buttons skipped it. Its ID
  was the same as the genre chips' row, so Kodi took one for the other. It has its own now.

## 0.1.75
- **Cinema mode.** A film's page has a Cinema mode button beside Play: trailers of other films
  in your libraries (their own trailer files; ones you haven't seen first), each after a
  Coming up card with its poster and a countdown, then your own intro clip if you've picked
  one, an Our feature presentation card with the film's logo, and the film. On a Coming up
  card, OK starts the trailer now and Back skips to the feature. While a trailer plays, the OSD
  has Next trailer and Skip to the feature (in JellyELEC images from the next one; until then,
  Stop moves on to the next card).
- Settings › **Cinema mode**, a new section: Trailers before the film (1 to 5), Which trailers
  (films not seen yet, or any), Coming up card (3 to 10 seconds, or Off), Feature presentation
  card, Your own intro clip, and Play button (just the film, or Cinema mode for a film started
  from the beginning).

## 0.1.74
- Settings › Picture and Sound › **Menu sounds**: Kodi's own Play GUI sounds setting, with
  its choices, so the clicks can be turned off without leaving JellyELEC. Some receivers
  lose the sound between clicks and take a few to find it again.

## 0.1.73
- Home: just after the box started, before the weather icon was known, the weather was
  written out (−3°C · Partly Cloudy) and ran into the library bar. It now shows just the
  temperature until the icon is known, picks the icon up within 15 seconds without waiting
  for a key press, and the library bar stops a little sooner, clear of it.

## 0.1.72
- Settings › Screensaver › **Try it now** shows the screensaver straight away, in the chosen
  look (Now Showing when it's Off), so you can see it without waiting. Any key brings you
  back to Settings.

## 0.1.71
- **Screensaver.** When JellyELEC sits idle, it shows films from your whole library, one at
  a time, cross-fading: **Now Showing** (a cinema lobby: the poster, title, details, plot,
  director and badges) or **Fanart** (the backdrop, full screen and drifting, with the logo).
  While a film is paused, after a while it shows the film's backdrop, how far in you are, the
  time left and when it would end, and later fades almost to black with a dim clock that
  moves every minute. Any key wakes it and does nothing else.
- Settings › **Screensaver**, a new section: Screensaver (Now Showing, Fanart or Off for
  Kodi's own), Start after, Next film, While a film is paused, and Dim while paused.

## 0.1.70
- Something to watch: 0.1.69 lost the look of the choices (no grey pill, and nothing to show
  which were chosen). They're back as faint grey pills, and a chosen one is filled purple,
  like the chips above the three picks.

## 0.1.69
- Something to watch: choosing a length, era or Seen it? other than the first could draw that
  choice's pill far too wide, over the choices beside it, until it was focused. The choices are
  plain buttons now and keep their own width.
- The three picks' details and plot were cut off partway through a line; each now shows two
  whole lines.

## 0.1.68
- **Something to watch.** A new button in the home screen's top bar, beside Search, for when
  you can't decide: choose a mood (your library's most common genres), a length, an era and
  whether you've seen it, and it shows three films from your libraries that fit, with Play
  and Details. A live count shows how many films match; Three more shows others, and Surprise
  me picks from everything not seen yet.
- Settings › Library: **Something to watch: remember my last choices** (Off to start with).
  When on, your choices are saved and a Same as last time button finds three more with them.

## 0.1.67
- **Up Next for films in a collection.** When a film's credits start, a card offers the next
  film in its movie collection, in release order, with the same countdown as episodes (Play
  now, or Resume now for a film you've started, and Hide). The collection is the one the film
  was opened from, or the one Jellyfin made from TMDB's. The credits start where Intro Skipper
  marks them, at a chapter named for them, or a set time before the end.
- Settings › Library: **Play next film in a collection** (On or Off) and **Film credits, when
  not marked** (3 to 10 minutes before the end; 6 to start with).

## 0.1.66
- The TMDB key screen's explanation lost its last line, and the note under the second QR code
  its third: the text has room for all its lines now, and the note is shorter.

## 0.1.65
- The TMDB badge at the top of a filmography was too narrow and showed "TM..."; it's wider.

## 0.1.64
- Settings › Cast Info › TMDB key opens its screen. It opened as a full window, which Kodi
  put behind Settings (a dialog), so nothing seemed to happen; it's a dialog now, like the
  other screens Settings opens.

## 0.1.63
- The note under a QR code (on the person card, a title's page and the TMDB key screen) had
  room for one line, so a note that wrapped lost its second; it now has room for two.

## 0.1.62
- **Person card.** Selecting someone in Cast and crew (or a person in search) opens their card:
  photo, their part in the title, born (and died) and where, a short biography, a QR code
  for their IMDb page, and their titles in your library. Look up details again asks Jellyfin
  to look them up (with an administrator's account).
- **Full filmography and where to watch,** with your own free TMDB key: everything someone has
  been in, with what you have ticked (it opens the title's page, ready to play), and for the
  rest, a page with the streaming services and places to rent or buy in your country.
- **Settings › Cast Info:** TMDB key (a screen explaining how to get a free key, with QR codes
  to sign up and to send the key from a phone), Biographies from Wikipedia, and Where to watch.
- README: a Cast info and TMDB section, on getting and adding a key, and that TMDB is free for
  personal use.

## 0.1.61
- The skin moves the Sound view's objects too. Each move from the add-on waited its turn
  with Kodi's drawing (about 25 ms each), so busy scenes still slowed the full-size view to
  about 10 frames a second. Now one property a frame carries every speaker's glow and every
  object's place (as bits, one slide each), and the skin glides objects between places at
  Kodi's own frame rate: one change a frame, however busy the scene.

## 0.1.60
- The full-size Sound view keeps up in busy scenes. Moving objects made 4–6 changes a frame
  there (objects cross more pixels at that size, and their sizes changed as they moved), so
  frames slowed to 8–10 a second. A frame now makes at most 3 moves, those furthest behind
  first; objects keep one size for the view's size; and shadows only move once they've moved
  6 pixels.

## 0.1.59
- A loud speaker brightens in the Sound view: the skin condition for it grouped with "( )",
  which Kodi doesn't read (it groups with "[ ]"), and logged an error for every speaker at
  start.

## 0.1.58
- The Sound view's timing in the log says which size it was measuring (corner or full),
  starts a new line when the size changes, and gives how often Kodi itself is drawing the
  screen. Logged every 10 seconds (was 20).

## 0.1.57
- The Sound view's speakers glow again. 0.1.56 marked each speaker's level with "|", which
  a skin condition reads as "or", so no glow ever showed; levels are now marked "s3g5.".

## 0.1.56
- The skin lights the Sound view's speakers. Kodi only takes one change from an add-on in each
  gap between its frames, so lighting each speaker took a frame each. Now every speaker's
  level goes in one property, and the seek bar's skin shows each glow at its strength and
  brightens a loud speaker by itself: one change a frame for all of them.
- Opening the Sound view only hides what was shown last time, rather than every image in the
  pool one by one, so it starts drawing straight away.

## 0.1.55
- The Sound view draws up to 20 times a second (was 12); a slow frame just makes the next
  one later.
- Each frame is drawn for the moment it reaches the screen, ahead by the time frames have
  been taking to draw.
- A speaker glows with the loudest moment since the last frame, so short hits between frames
  still show.

## 0.1.54
- The Sound view keeps up with the sound. Each change to the picture waits its turn with
  Kodi's own drawing, and a frame made around a hundred of them, so the view fell behind and
  only moved now and then. It now makes a handful: controls are looked up once each time the
  seek bar opens, objects move only once they've moved a couple of pixels, sizes change in
  steps, and a speaker's glow has a few brightness steps.
- How fast the Sound view draws is written to the log every 20 seconds.

## 0.1.53
- If Kodi goes down mid-film, Jellyfin is told the playback stopped the next time JellyELEC
  starts, at the last position reported. Before, the server showed the box still playing.

## 0.1.52
- Opening the Sound view a second time could crash Kodi: it held on to the seek bar's controls
  from before the window closed, and using them brought Kodi down. Controls are now looked up
  afresh each frame, and only while the seek bar window is open.

## 0.1.51
- The Sound view showed its room and words but no speakers or objects: the skin hid them with
  a fixed condition, which Kodi keeps over the add-on's own requests to show them. They now
  start off screen, and the view shows, places and hides them itself.

## 0.1.50
- The Sound view: during a film, the film's sound drawn over the picture, read by Soundstage
  on the server (github.com/fattykidd/soundstage). A room seen from behind the seat, with each
  speaker of the playing track lit by how loud it is, and Atmos and DTS:X objects where the mix
  puts them, a shadow on the floor under those in the air. Timed by Kodi's own clock, so it
  keeps step with the picture.
  - Opens with the blue key (or another set in Settings), F9 on a keyboard, the OSD's new Sound
    button, or `RunScript(script.jellyelec,soundstage)` from a remote's custom command or home
    automation. Press again for full screen, again (or Back) to close.
  - It's drawn in the seek bar's window, so seeking, pausing and every other key work as usual
    while it's open. It steps aside for the OSD and JellyELEC's panels.
  - Settings › Picture and Sound: Sound view (Off; On, with Soundstage on the Jellyfin server;
    or On at another address), Sound view key, and Sound view sync, to move it later to match
    a receiver's processing.

## 0.1.49
- Cast and crew (on details pages and in Search): a person's initials showed faintly through
  their photo, as photos are drawn slightly see-through. The initials now only show when
  there's no photo.

## 0.1.48
- The chapter list said "This title has no chapters" when Jellyfin had none stored, even though
  the file has them (Kodi's OSD showed "Chapter 12 of 19"). It now asks Jellyfin again rather
  than trusting details that may be out of date, and if Jellyfin still has none, lists Kodi's
  own chapters: numbered, without names, times or pictures, with the one playing marked.
  Picking one steps Kodi's player to it. (Refreshing the title's metadata in Jellyfin brings
  its own chapters back.)

## 0.1.47
- The badge card's HDR10, HDR10+ and HLG badges didn't show: the skin only knew Dolby Vision's
  colour. They now show in the same purple.
- "Open JellyELEC when the box starts" is now "Start JellyELEC with the box", under Account and
  Power just above Exit to Kodi (it was under This Box). Exit to Kodi mentions it (issue #5).

## 0.1.46
- Settings › Picture and Sound › signde PPI: not installed, OK installs it (signde's
  repository, the newest on its page, then the add-on from it; Kodi asks to confirm), and
  installed, OK opens its own settings, such as to turn off its "On playback start" logos.
- Settings › Add-ons and Updates › Install from a repository: JellyELEC closes and Kodi's add-on
  browser opens at its list of repositories. Leaving it opens JellyELEC again.

## 0.1.45
- The badge card fades out at the end instead of vanishing, and its background is more
  see-through.
- The log no longer notes the skin's conditions each time the card shows (added to track down
  0.1.41's card that never appeared).

## 0.1.44
- The badge card's colours are toned down a little more, and the delay defaults to 3 seconds
  again. Time on screen is 5, 10, 15 or 20 seconds, 5 by default.

## 0.1.43
- The badge card's colours are softer: a fainter glow, a lighter tint and greyer outlines on
  the purple and blue badges, a dimmer accent bar, and the same white text on every badge.
- Settings › Picture and Sound › Badge card delay: how long the card waits once the video is
  playing (3 to 15 seconds, 3 by default), so it can arrive after the TV, receiver or video
  processor have finished switching modes.
- Settings › Picture and Sound › Badge card time on screen: 5, 10, 15 or 20 seconds (5 by
  default).

## 0.1.42
- The media badge card still didn't appear: everything said it should, but on p3i the
  full-screen video window's own controls aren't drawn. The card is now a skin dialog of its
  own (in place of the skin's unused top bar overlay), the way the OSD and seek bar are,
  opening and closing by itself. It also stays hidden while player info is up.

## 0.1.41
- The media badge card didn't appear: the skin also hid it while Kodi's zoom message label
  held text, which it keeps after the message goes. It now goes by whether that message is
  showing. It no longer hides for the seek bar either, only for the OSD.
- Once the card is up, the log notes what decides whether the skin shows it, in case it still
  doesn't.

## 0.1.40
- The media badge card shows when resuming too, not only when starting from the beginning.
  Seeks and chapter jumps still don't bring it back.

## 0.1.39
- A media badge card when a movie or episode starts from the beginning (or Up Next plays the
  next one): a frosted card at the top left with the clear logo, the year or episode, badges
  sliding in one by one (resolution, Dolby Vision with its profile or HDR in purple, the audio
  track playing and Atmos or DTS:X in blue, its language), and the running time and Ends at.
  It waits until the picture is really playing, plus 3 seconds for the TV and receiver to
  finish switching, shows for 10 seconds and fades out. It stays out of the way of the OSD,
  the seek bar and Kodi's zoom messages, and doesn't show when resuming.
- Settings › Picture and Sound › Media badges when playback starts: JellyELEC's card, signde
  PPI's codec logos (offered when signde PPI is installed; JellyELEC's card then stays hidden),
  or Off. With JellyELEC's card chosen and signde PPI installed, the description reminds you to
  turn off signde's own "On playback start" logos (issue #3).
- The OSD's Player info button opens signde PPI's overlay when it's installed, in place of
  Kodi's player process info.

## 0.1.38
- A show's Seasons row: the unwatched count is a purple badge on the poster's corner, in place
  of the "9 unwatched" line under the name, which was cut off at the bottom of the screen and
  at the side.
- The home spotlight's plot shows four whole lines; the fourth was cut in half.
- The project page's tour has screenshots from a real box.

## 0.1.37
- The SSH password can be anything you like: JellyELEC sets it itself (hashed as passwd would)
  instead of through passwd, which turned down passwords it thought were too weak. The
  6-character minimum is gone too; it just can't be empty.

## 0.1.36
- Picking the audio and subtitles before Play moves to its own button on the detail page,
  Audio and subtitles (shown when there's a choice), instead of the Media info cards. It opens
  a menu with what's picked for each (or Default); each opens a picker like the OSD's, with
  Subtitles off first, and Back to the defaults clears both. A dot on the button shows that
  something other than the defaults is picked. Media info is back to information only.
- Choosing another Version clears the tracks picked for the old one.

## 0.1.35
- Pick the audio track and subtitles before pressing Play (issue #4): on a title's Media info,
  OK on an audio or subtitle card (or the new Subtitles off card) picks it, marked with a blue
  ring and "Plays with this"; OK again un-picks it. When playback starts, JellyELEC switches to
  the picked tracks. A pick lasts while the title's page is open. External subtitle files
  (SRT, ASS, VTT) can be picked too: JellyELEC fetches the one picked from the server.
- The next episode plays with the same audio and subtitles as the last one, as picked before
  playing or changed in the player: the same language, and forced, hearing impaired or
  commentary alike, when it has them. Settings › Library › Next episode's audio and subtitles
  turns this off ("Its own defaults").

## 0.1.34
- The weather's location is chosen in JellyELEC: type a town on the JellyELEC keyboard, pick it
  from Open-Meteo's place search ("Regina · Saskatchewan, Canada"), and JellyELEC writes it into
  the Open-Meteo add-on's settings (name, position and time zone) and fetches its weather. The
  add-on's own settings screen no longer opens. A different weather add-on, chosen in Kodi,
  still uses its own settings.
- Settings › Network and Sharing › Weather shows the place ("Calgary") instead of "On".

## 0.1.33
- Kodi's busy spinner (while playback starts, an add-on installs and so on) is JellyELEC's own:
  a small dark card in the middle of the screen, with a blue arc turning round a faint ring.
  It shows from the restart after updating.
- Bluetooth's Pair a new device says that devices without a name aren't shown, while it's
  looking. (Bluetooth is still untested with a real device.)
- The message on an empty panel (Network, Bluetooth, the file browser) wraps onto more lines
  instead of being cut off.

## 0.1.32
**Bluetooth is untested:** it was built without a Bluetooth device to try it with. If you use
it, please report how it goes (Settings › This Box › Copy logs to USB, and a bug report on
GitHub).

- JellyELEC's own Bluetooth screen (Settings › Network and Sharing › Bluetooth), built like the
  Network screen. Paired devices: Bluetooth on or off, and the paired devices; OK connects or
  disconnects one, or forgets it. Pair a new device: the devices in range, looked for again
  while the list shows; OK pairs one, shows any code a keyboard needs typed, then trusts it (so
  it reconnects on its own) and connects to it.
- Setup's Wi-Fi and Bluetooth steps open JellyELEC's Network and Bluetooth screens, in place of
  CoreELEC's settings.

## 0.1.31
- Wi-Fi networks whose router also offers WPS (most home routers) are joined in JellyELEC, not
  sent to CoreELEC's settings: WPS was taken for a kind of security JellyELEC can't join. WPA3
  networks are joined too. Only WEP and enterprise networks still need CoreELEC's settings, and
  their description now says OK opens them.

## 0.1.30
- JellyELEC's own Wi-Fi screen, under Settings › Network and Sharing › Network › Wi-Fi: turn
  Wi-Fi on or off, and see the networks in range (connected first, then saved ones, then by
  signal), looked for again every few seconds while the list shows. OK joins a network (the
  JellyELEC keyboard for its password), connects to a saved one, or on the connected one offers
  Disconnect and Forget; the menu button forgets a saved one. Join a hidden network asks for its
  name and password. A wrong password says so and lets you type it again.
- Wi-Fi address: the connected Wi-Fi network's IP address, automatic or manual, with the same
  checks and the same safety net as wired.
- Networks are joined by handing connman a small settings file with the network's name and
  password (jellyelec_<network>.config in /storage/.cache/connman), since connmanctl only takes
  passwords at an interactive prompt.

## 0.1.29
- Settings › Network and Sharing › Network (was Wi-Fi) opens JellyELEC's own Network screen,
  and shows how the box is connected and its address ("Wired · 192.168.1.50").
- Wired: the cable's status and speed, and its IP address, automatic (the router chooses) or
  manual (a fixed address, subnet mask, gateway and DNS servers). Manual starts from the address
  the router gave, and each value is checked as it's typed. Once applied, the box makes sure it
  can still reach the gateway; if it can't, the previous settings go back.
- Wi-Fi: joining a network is still in CoreELEC's settings, reached from the same screen.
  JellyELEC's own Wi-Fi screen is next.

## 0.1.28
- Settings' section names are in title case: Picture and Sound, This Box, Network and Sharing,
  Add-ons and Updates, Account and Power.
- Settings, the file browser and the busy popup no longer ask Kodi to focus a list that's still
  empty or a hidden Cancel button as they open (harmless, but it left errors in the log).

## 0.1.27
- Settings › This box › Copy logs to USB: saves the logs to a USB stick as one zip named with
  the date and time (this session's log, the one before it, and the latest crash report if
  there is one), for attaching to a bug report. With one stick in, it copies straight away;
  with more, it asks which. It says when it's safe to unplug.
- The Updates section of Settings is now Add-ons and updates.

## 0.1.26
- Install from a zip file is JellyELEC's own: places on the left (Downloads, each USB drive,
  the whole box), and the open folder's folders and zip files on the right, each zip with what
  it holds, read from the zip ("JellyELEC 0.1.26", "replaces 0.1.25"). OK opens a folder or
  offers to install the zip; Back goes up a folder, then to the places, then closes.
- JellyELEC installs the zip itself: any add-ons it needs come from Kodi's repositories, then
  the new version is swapped in for the old in one step (the old one is put back if anything
  goes wrong), and Kodi picks it up and turns it on. "Unknown sources" no longer needs
  allowing. A new JellyELEC is followed by the restart prompt.

## 0.1.25
- Keyboard: Back cancels a field that starts filled in (the box name, say) instead of deleting
  its letters one by one. Once something's been typed, Back deletes a letter at a time, and
  cancels again once the field is back as it started or empty. Delete and Clear still edit the
  starting text.

## 0.1.24
- JellyELEC's own keyboard, in place of Kodi's, for the box name, the server address, the
  username and password, and the SSH password: a card with the text so far and three pages of
  keys (lower case with . : / - for addresses, capitals, and symbols), plus Space, Delete,
  Clear and Done. Passwords show as dots until Show is pressed. Back deletes a letter, and with
  nothing typed cancels.

## 0.1.23
- Up Next: near the end of an episode, a card in the bottom-right corner shows the next one
  (its picture, season and episode, name, show and runtime) with a countdown. When it runs
  out, the next episode plays from the start; Play now starts it straight away; Hide, or Back,
  lets the episode play to its end and stop. It appears where Intro Skipper says the credits
  start, or else 30 seconds before the end, and crosses into the next season. The countdown
  pauses while the episode is paused.
- Settings > Library > Play next episode: after 10, 15 (the default), 20, 25 or 30 seconds, or
  Off, where Up Next waits for Play now.
- Skip intro: over Intro Skipper's intro, a Skip intro button for 10 seconds. OK jumps past the
  intro; Back hides it; any other key hides it and opens the OSD, which has its own Skip intro
  button (top right, Up from the buttons) for as long as the intro runs. Intro Skipper's markers
  are read from Jellyfin's media segments, or else from the plugin itself.

## 0.1.22
- Sound through a receiver: the audio device is p3i's "HDMI Multi Ch PCM" again, as p3i sets
  it. JellyELEC had moved it to the plain HDMI device, which only carries two channels of PCM,
  so multichannel AAC (and anything else Kodi decodes itself) came out as stereo. Bitstreamed
  formats (Dolby Digital, Atmos, TrueHD, DTS) still go out of the HDMI passthrough device. Boxes
  set up before this are moved over once, at the next start.

## 0.1.21
- Recently Added in a TV library lists a season when new episodes arrive in one (The Sandman's
  Season 2, say). Opening it now goes straight to that season's episodes. It had opened an
  info page meant for a single video, whose Play button then failed with "Couldn't get
  playback details from the server". From the spotlight, a season's Play starts the show's next
  episode, and More info opens its episodes.

## 0.1.20
- Chapter list (Back during a movie or episode) restyled to match: the picture fades to dark
  behind it as under the seek bar, rounded cards with the purple ring, the chapter's number on
  a dark tile when Jellyfin has no picture for it, "Playing now" on the chapter that's playing,
  and a pill Stop button.

## 0.1.19
- Spotlight buttons: Right from Play goes to More info (it had skipped to the next title), Left
  from Play shows the previous title, and Down shows the focused poster in the spotlight. The
  two buttons sit side by side at fixed widths, so only JellyELEC moves focus between them.

## 0.1.18
- Spotlight layout: the details line sits in a dark pill, the resolution and audio badges show
  under it in every mode (their row keeps its place for titles without any), then four lines of
  plot, then Play and More info, then dots showing which of the spotlight's titles is up.
- Up and Down go top bar, buttons, rows and back, one step at a time; Up from the top row lands
  on the buttons and brings back the spotlight's titles.
- On the buttons, Left from Play shows the previous title and Right from More info the next.
  The spotlight keeps cycling while the buttons have focus; each key press restarts its wait.
- The spotlight always matches what has focus: its own titles on the top bar and the buttons,
  the focused poster in the rows.

## 0.1.17
- Spotlight buttons: Up goes to the top bar and Down to the rows again.

## 0.1.16
- Spotlight: while the top bar or the spotlight's buttons have focus, Play and More info sit
  right under the details line, in place of the badges, so they're in the same place for every
  title and library. The plot is back to four lines under them. Once a poster in the rows has
  focus, the buttons give way to its badges.

## 0.1.15
- Spotlight: the plot is three lines (it still scrolls when longer), and the Play and More info
  buttons sit up under it, leaving clear space between them and the rows below.

## 0.1.14
- The spotlight has buttons: Play (Resume for something part-watched, Watch for a Live TV
  channel) and More info. Down from the top bar lands on them, and Down again goes to the
  rows. A show plays its next episode. The spotlight holds still while its buttons have focus.
- Back from the first library in the top bar now goes on to Settings.

## 0.1.13
- Cycling spotlight: while the library bar has focus, the home screen's spotlight takes turns
  with ten random unwatched movies or shows from the library (ones with fanart), fading to the
  next every nine seconds. A key press restarts the wait. Moving into the rows shows the focused
  poster as before; Live TV's page still shows its most recent channel.

## 0.1.12
- Settings restyled: sections on the left (Picture and sound, Library, Live TV, This box,
  Network and sharing, Updates, Account and power), and the focused section's settings on a
  panel on the right, with what the focused setting does at the bottom. The focused setting
  has the purple ring the cards use, in place of the pink bar. Back goes from the settings to
  the sections, then closes.
- Setup restyled: progress dots and "step 3 of 5" above each step, a large title, and the
  choices as pill buttons. The Quick Connect screen matches.
- A new font size for those titles. Fonts are now added to the skin one by one, so a font added
  in an update goes in too (it shows from the next restart).

## 0.1.11
- Search: Live TV results now match what you type. Jellyfin's guide ignores a search term (it
  was returning whatever was on next), so search fetches the next 12 hours of the guide once
  and matches programme titles itself. Programme cards now show their picture or channel logo.

## 0.1.10
- Search: Up and Down move between the result rows (Movies, Shows, Episodes and so on),
  skipping any row with no matches.

## 0.1.9
- Search, from the new search button beside Settings on the home screen's top bar. One search
  across the whole server: an a-z keyboard on the left, and results on the right in rows
  (Movies, Shows, Episodes, People, Live TV) that fill in a moment after typing stops.
- Moving into the results shows a slim strip above them, with the title, details and badges,
  and the result's fanart, faintly.
- A movie, show or episode opens its info screen; a person, all their titles; a channel, or a
  programme on now, plays; a programme still to come opens the guide on its channel.
- Back goes from the results to the keyboard, then deletes a letter at a time, then closes.
  Searches that led somewhere are kept under Recent.

## 0.1.8
- Notifications: the purple accent is a straight line again (it had come out as a small
  diamond). The text viewer's scroll bar is drawn the same way, so it can't do the same.

## 0.1.7
- Picker panel: the focused option's blue pill has smooth round ends. Its rounded edge was
  being stretched from the wrong part of the texture, which left the ends jagged.

## 0.1.6
- The picker panel (Power, Version and the other lists) dims the screen beside it and is solid,
  as the other popups are, so the screen behind no longer shows through. During playback it
  stays see-through with no dimming, so the video stays in view.
- Progress popup: the bar is a straight, even line (it had come out tapered at the ends).

## 0.1.5
- Live TV seek bar: the programme's title is back. The channel's logo had taken the title's
  place (as a film's clear logo does); it's now smaller, with the programme's title under it.

## 0.1.4
- Themed popups. Questions and messages (the restart prompt, sign out, update and setup
  messages and the rest) are a dark card over the dimmed screen with pill buttons, the first
  one focused in blue. Progress (Check for updates, Update add-ons, system updates) has a blue
  progress bar and Cancel where the work can be stopped. The Dolby Vision instructions open in
  a text viewer that scrolls with Up and Down.
- Lists (Version, Power, connection type, Bluetooth, Weather, choosing a server, Resume or
  Play from beginning) use the picker panel on the right.
- Kodi's notifications are restyled in the skin to match: a dark card in the top-right corner
  with a purple accent.
- The on-screen keyboard and the file browser are still Kodi's for now.

## 0.1.3
- Restarting into a new version now restarts the box (about half a minute). Restarting only
  Kodi, by RestartApp or as a service, left the menus unscaled when a video changed the display
  mode, so the OSD and guide were far too big over Live TV; only a full start sets the display
  up properly. Settings > Power is now Restart the box (which puts the installed version's skin
  screens in first) and Power off.

## 0.1.2
- Restart JellyELEC (and the restart after an update) restarts Kodi as a service, the way the
  box starts it, instead of with Kodi's RestartApp. After RestartApp the menus weren't rescaled
  when a video changed the display mode, so the OSD and guide were far too big over Live TV
  until the box was rebooted.

## 0.1.1
- Home's Live TV page has a Recent channels row: the last 12 channels watched (for at least
  10 seconds, so flicking past one doesn't count), newest first. Each card shows the
  programme's picture (or the channel's logo), what's on, until when, and its progress, and
  the spotlight shows the programme. OK starts the channel full-screen; Back goes to the guide,
  and Back again returns to Home.

## 0.1.0
- Restarting into a new version: JellyELEC notices when a newer version has been installed
  (from Check for updates, a zip file, or anything else) and offers to restart, once nothing
  is playing. It puts the new skin screens in first, then restarts Kodi (a few seconds, not a
  reboot), so one restart loads everything: no more rebooting twice.
- Settings > Power > Restart JellyELEC does the same by hand. Check for updates restarts the
  same way after installing. (Replaced by a full restart in 0.1.3.)

## 0.0.99
- Live TV plays with FFmpeg Direct's timeshift, so a channel can be paused and rewound.
- Live TV OSD: Back 30 seconds and Return to live take the place of the skip buttons.
- Live TV seek bar shows the programme: the channel's logo, the programme's title, channel and
  times, its own progress bar, time in, time left and Ends at, and "0:30 behind live" after
  a rewind. It moves on to the next programme by itself.
- Live TV list: channel numbers are gone, giving the titles more room.

## 0.0.98
- Settings > Update add-ons: Kodi checks its repositories and installs any add-on updates,
  then JellyELEC lists what changed. Automatic updates stay off otherwise; a skin update is
  re-patched straight away, with a restart to finish.
- Settings > Install from a zip file: Kodi's zip install, asking to allow "Unknown sources"
  first if it's off.

## 0.0.97
- Live TV in the v2 look: channel logos on dark tiles, rounded focus with a ring, a blue
  progress bar and "Watching" for the channel playing, and on the right the live picture
  (framed in Jellyfin blue) or, when nothing's playing, the programme's own picture from the
  guide data (or the channel's logo), with the title, time, plot and what's next.
- Specials read "Special · Name" in place of "S0 · Name".

## 0.0.96
- Episodes screen in the v2 look: the show's fanart and clear logo, seasons as a bar with a
  blue pill and underline, episode rows with rounded thumbnails, progress bars and a check for
  watched ones, and the focused episode's details on the right (S1 E2 · Name, Ends at,
  resolution and audio badges, plot). Back goes up to the seasons, then closes.
- Detail page: the plot starts just under the last detail line, so shows (no director or media
  badges) no longer have a gap above it, and get more room for the plot.

## 0.0.95
- Subtitles stay off when a video starts, apart from forced ones (foreign-language dialogue
  and signs): Kodi's "Preferred subtitle language" is set to Forced only once per box.
- Settings > Subtitles: Forced only, Off, or Follow the file, in JellyELEC's picker.

## 0.0.94
- Player: a focused OSD button keeps its round shape, with its ring in Jellyfin blue, in place
  of the filled blue shape that grew on focus.

## 0.0.93
- Player: the seek bar was drawn over the OSD, and its dark backing covered the buttons. The
  OSD now draws above it, and darkens behind its own buttons; the seek bar's backing stops
  above them.
- The focused button's name gives way to "OK hides player info" while the stats show.

## 0.0.92
- Player: the OSD shows at full brightness. The fade added in 0.0.89 to hide it behind Player
  info's stats was leaving the whole OSD dimmed; it's gone, and the stats sit over the OSD.

## 0.0.91
- Player: each OSD button has a bright white ring around a light fill, so it stands out on a
  projector; the focused one grows a little as well as turning blue. The dark pill behind the
  row is gone.

## 0.0.90
- Player: the OSD's buttons sit on a near-black pill, with a lighter fill and full-white icons,
  and the focused button's name is larger and brighter.
- OK closes Player info's stats (JellyELEC's key map sends OK there to the close command).

## 0.0.89
- Estuary's top bar (logo, chapter, a second clock) no longer shows over playing video: its
  overlay window is replaced with an empty one.
- Player info keeps the OSD open underneath, faded out: OK hides the stats again, and closing
  the OSD closes them too.

## 0.0.88
- Player info closes the OSD and shows Kodi's player process info on its own; the seek bar
  stays hidden while it's up.

## 0.0.87
- Player: the seek bar and OSD are much darker behind their text and buttons, so they read
  over bright scenes.
- Player info opens Kodi's player process info (and closes it on a second press).
- The skin's own full-screen top bar no longer shows above JellyELEC's; the full-screen window
  only shows buffering and Kodi's zoom and aspect messages.
- The seek bar shows "Chapter 4 of 20" (some files name chapters by their time).

## 0.0.86
- The player has JellyELEC's own OSD and seek bar in place of the skin's.
  - Seek bar: clear logo or title, episode or year line, badges, a Jellyfin-blue progress bar,
    the time (where a seek will land, while seeking), the chapter name, and Ends at.
  - OSD buttons: Chapters, back 10 seconds, Play/Pause, forward 30 seconds, Audio, Subtitles,
    Player info (Kodi's player process info) and Stop.
- Audio and subtitle pickers in JellyELEC's look, with Jellyfin's track names. Live TV gets them too.
- The skin patch (and the image build) copies in the OSD, the seek bar and their textures.

## 0.0.85
- Detail page: the studio, genre and director chips can be selected, as can anyone in Cast and
  crew. Each opens every title in your libraries that shares it.

## 0.0.84
- Detail page: a **Media info** panel (the file, then a card for each video, audio and subtitle
  track, including the Dolby Vision profile) and an **Artwork** viewer.

## 0.0.83
- Home: refreshing the rows after a detail page no longer empties them for a moment, which could
  leave the row above showing in place of the focused one.

## 0.0.82
- Detail page: the studio and genres show as chips, and the directors on their own line.
- More readable over bright fanart: darker fade, text shadows, and badges with a dark fill.
- The plot has its own space, so it can't run into the lines above.
- Cast headshots are true circles.

## 0.0.81
- New detail page in the v2 look: pill buttons (Resume or Play, From start, Trailer, Version),
  Watched and Favourite toggles saved to Jellyfin, Ends at, and rows for Seasons, Cast and crew,
  More like this, and Special features.

## 0.0.80
- Home: Left from Settings goes to the last library, so the top bar wraps both ways.

## 0.0.79
- Home: Right from Settings goes back to the first library.

## 0.0.78
- The box name is also saved in CoreELEC's settings add-on, so it stops putting "CoreELEC" back
  at boot.

## 0.0.77
- Home: a shade at the top of the fanart and text shadows, so the top bar and weather read over
  bright artwork.

## Earlier (0.0.1 to 0.0.76)

### Home and library
- The v2 home screen: library bar, spotlight, and rows of landscape cards and posters.
- Library pills in Jellyfin blue (#00A4DC), sized to their names and sliding along, with a blue
  underline for the library being shown.
- Ends at, a resolution and audio line, then badges as the default (with a Text option in
  Settings).
- Collection artwork borrowed from a movie in the collection.
- Weather icons, Open-Meteo in place of Gismeteo, and regional settings in JellyELEC.
- Back from a row returns to the library bar, and Down then goes to the first row.

### Setup, sound and picture
- Quick and Custom setup, server discovery, Quick Connect and password sign-in.
- How the box is connected (TV, AV receiver, or receiver and video processor), with audio
  passthrough set to plain HDMI.
- Dolby Vision module installation, LLDV detection (including p3i's "DV-LL" label), and p3i T5's
  "DV Output Signal Type for Video Processor", defaulting to HDR10 4:2:2 12-bit.
- Wi-Fi, box name (applied to the network and Samba too), time zone, SSH, file sharing,
  Bluetooth, weather, and remote control from other devices.

### Playback and Live TV
- Direct play with progress reported to Jellyfin, versions, trailers, special features,
  episodes, and the chapter list on Back.
- Live TV: channel list, guide with the live picture in a corner, channel up and down, and a
  watchdog that reconnects stalled channels.

### Appliance, images and updates
- Appliance mode, the jellyfish splash, and JellyELEC's startup screen in place of Kodi's home
  screen. The skin copy in /storage is patched too, so Estuary no longer flashes at boot.
- JellyELEC images remastered from p3i releases, with update tars that update a box without
  reflashing.
- After a system update, Kodi's CoreELEC settings are reset and the Dolby Vision settings redone.
- Settings > Check for updates for the add-on and the system.
- A GitHub workflow that watches for new p3i releases, opens a pull request, and builds a test
  image; another that publishes images.
