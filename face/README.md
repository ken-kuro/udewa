# Udewa watch face

A digital Wear OS face in [Ma no Iro](https://github.com/ken-kuro/ma-no-iro), drawn as an editor buffer. It needs no phone companion. Built and tested on a Xiaomi Watch 2 (Wear OS, API 34).

| 黒紫 Kuromurasaki | 白緑 Byakuroku |
| --- | --- |
| ![Kuromurasaki](screenshots/kuromurasaki.png) | ![Byakuroku](screenshots/byakuroku.png) |

| Line | Shows |
| --- | --- |
| 1 | The time. The cursor is lit on even seconds. |
| 2 | `date("Wed 23 Dec")` |
| 3, 4 | The readings, one line or two. `temp(28.5)` is the current temperature from Xiaomi Weather: the decimal is shown as received, and a reading ending in `.0` is shown whole. `batt`, `steps` and `bpm` are the watch’s own battery level, step count and heart rate. `kcal` and `stand` are calories and hours stood, from Mi Fitness, shown as received. |
| last | `next("title")`, then `at("time")`: the next calendar event. The title has up to three lines, or two under two lines of readings. |

A missing value reads `null`. Tapping the date opens the weather app, and tapping the event opens the calendar. A tap on a readings line opens the app of its first reading that has one: the weather for `temp`, Mi Fitness’s activity page for `steps`, `kcal` and `stand`, and its heart rate page for `bpm`. A line with only `batt` opens the weather. Two to five discs on the lower arc open apps. The design was agreed as mockups in [design/faces.html](../design/faces.html), written by `tools/gen-design-board.py`.

## Install

You need Java 17, the Android SDK (platform 34) and the watch connected over ADB.

    sh tools/face-install.sh

Run it from the repository root.
The script checks that the face matches the palette, builds it, installs it and makes it the active face. To build without a watch, run `./gradlew :face:assembleDebug`.

If `adb devices` does not list the watch while wireless debugging is on, run `sh tools/watch-connect.sh`. It finds the watch’s address with `dns-sd` and connects to it.

Settings are kept across an update. To see a changed default, uninstall the face first.

### Release build

A release build is signed with your own key, which stays outside the repository. Create a key once with `keytool`, then write `keystore.properties` in the repository root with `storeFile`, `storePassword`, `keyAlias` and `keyPassword`. Both files are ignored by git.

    sh tools/face-install.sh release

A debug build and a release build are signed differently, so uninstall one before installing the other.

## Customize

Long-press the face and open its settings.

- **Flavor.** Kuromurasaki (default) or Byakuroku. The label has no room for the full names.
- **Shortcuts.** A set of discs, left to right:
  - Daily (default): Play Store, Shazam, YouTube Music, Maps, Wallet
  - Music: Shazam, YouTube Music, SoundCloud
  - Out: Maps, Wallet, Camera, Compass
  - Notes: Gmail, Keep, Messages, Recorder
  - Minimal: App launcher, Wallet
- **Readings.** What lines 3 and 4 show:
  - Essentials (default): `temp batt`
  - Day: `temp batt`, then `steps bpm`
  - Workout: `bpm kcal`, then `steps batt`
  - Desk: `stand batt`, then `steps`
  - Battery: `batt`
- **Blinking cursor.** Off leaves the cursor lit.
- **Line numbers.** Off removes the gutter.
- **Event in always-on.** Off hides the event when the screen dims.

The temperature is fixed to Xiaomi Weather, calories and standing hours to Mi Fitness, and the event to the next calendar event; none is chosen on the watch. `temp(null)` means Xiaomi Weather’s text was missing or not in the form the face expects.

Sets are tables in the source, so the watch’s settings stay short. To change a set or add one, edit `SETS` in `tools/udewa_apps.py` or `READING_SETS` in `tools/udewa_readings.py` and run `tools/gen-face.py`. To add an app, add it to `APPS` with its package and a line glyph, and also run `tools/gen-face-icons.py`. [AGENTS.md](../AGENTS.md) walks through rebuilding the face for another watch.

## Remove

    adb uninstall io.github.kenkuro.udewa

## Generated files

- `src/main/res/raw/watchface.xml` and `src/main/res/values/strings.xml` come from `tools/gen-face.py`. Do not edit them. Run the generator with `--check` to confirm the committed files still match the palette, whose version and checksum are recorded at the top of `watchface.xml`.
- `src/main/res/drawable-nodpi/ic_*.png` come from `tools/gen-face-icons.py`. They are white line glyphs that the face tints with `text`.
- `src/main/res/font/` holds JetBrains Mono, copied from the Nerd Font build. Its licence is in [FONT-LICENSE.txt](FONT-LICENSE.txt).

## Colour

The face is drawn as an editor buffer, so it uses the palette’s editor roles directly.

| Element | Token |
| --- | --- |
| Ground | `base` |
| Band behind the time | `hl_med` |
| Time | `text` |
| Function names: `date`, `temp`, `batt`, `steps`, `bpm`, `kcal`, `stand`, `next`, `at` | `function` |
| Strings: the date, the event | `string` |
| Numbers: the readings | `special` |
| `null`, for a missing value | `keyword` |
| Brackets and quotes | `subtle` |
| Line numbers | `muted` |
| Shortcut discs and the rail | `overlay` |
| Shortcut icons | `text` |
| Cursor, the one point of attention | `seed` |

In always-on mode the ground is black and syntax colour falls back to two ink steps: `text` and `muted` in Kuromurasaki, `base` and `dim` in Byakuroku. The band, the cursor, the rail and the shortcuts are absent, and the text moves to the middle of the screen.

Two points depart from Ma no Iro as written.

- **The always-on ground is `#000000`.** It is the only colour not from the palette. Ma no Iro says neither flavor uses pure black, but an always-on OLED face should keep unlit pixels off.
- **This is an application of the palette, not a port.** Ma no Iro’s port requirements are written for editors and do not apply to a watch face.

## Verified on the watch · 23 December 2026

- Both flavors in active mode, with a live temperature, battery level and calendar event.
- Always-on mode in both flavors: black ground, ink only, no cursor or shortcuts, text in the middle of the screen.

| Kuromurasaki, always-on | Byakuroku, always-on |
| --- | --- |
| ![Kuromurasaki always-on](screenshots/kuromurasaki-ambient.png) | ![Byakuroku always-on](screenshots/byakuroku-ambient.png) |

- The watch’s editor has four pages: Flavor, Shortcuts, Readings and the options. Turning the crown steps through the five shortcut sets and the five readings sets, and the face follows each time, including the event moving down a line and its number changing from 4 to 5.
- The Day readings on the real face in both flavors, in active and always-on mode, with live steps and heart rate.
- A disc tap opens its app (Maps, from the Daily set). In an earlier build with one page per disc, each of the thirteen apps opened.
- Taps in every readings set: the date and a `temp` line open Xiaomi Weather, `bpm kcal` opens Mi Fitness’s heart rate page, the other fitness lines open its activity page, a `batt` line opens the weather, and the event opens the calendar, including on its first line.
- Calories and standing hours show live values in the Workout and Desk sets, in active and always-on mode.

The editor is the watch’s own, so some of it cannot be changed from here:

- Each list shows names only. The face behind it shows the discs.
- The name label sits over the lowest discs.
- The editor closes after about ten seconds without input.

Not yet checked on this layout:

- A day with no event.
- The Workout and Desk sets in Byakuroku.

An event title too long for its lines is cut with `...` and keeps its closing `")`. This was checked with three lines under one line of readings and with two lines under two.

Heart rate reads `bpm(null)` while the watch has no reading, as it does just after the face starts.

Temperature readings were checked on the watch: decimals, whole numbers, negatives, zero, three digits and a missing reading.
