# Udewa watch face

A digital Wear OS face in [Ma no Iro](https://github.com/ken-kuro/ma-no-iro), drawn as an editor buffer. It needs no phone companion. Built and tested on a Xiaomi Watch 2 (Wear OS, API 34).

| 黒紫 Kuromurasaki | 白緑 Byakuroku |
| --- | --- |
| ![Kuromurasaki](screenshots/kuromurasaki.png) | ![Byakuroku](screenshots/byakuroku.png) |

| Line | Shows |
| --- | --- |
| 1 | The time. The cursor is lit on even seconds. |
| 2 | `date("Wed 23 Dec")` |
| 3 | `temp(28.5) batt(98)`: the current temperature from Xiaomi Weather and the watch battery. The decimal is shown as received, and a reading ending in `.0` is shown whole. |
| 4 | `next("title")` on up to three lines, then `at("time")`: the next calendar event. |

A missing value reads `null`. Tapping line 2 or 3 opens the weather app, and tapping the event opens the calendar. Up to five discs on the lower arc open apps. The design was agreed as mockups in [design/faces.html](../design/faces.html), written by `tools/gen-design-board.py`.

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
- **Shortcuts.** How many discs to show: 5 (default), 4, 3 or 2.
- **Shortcut 1 to 5.** The app each disc opens, left to right. The defaults are Play Store, Shazam, YouTube Music, Maps and Wallet. The others are App launcher, Recorder, Compass, SoundCloud, Gmail, Keep, Messages and Camera.
- **Weather.** On the Complications page, tap the outlined lines to choose where line 3 gets its text. Xiaomi Weather is the default.
- **Blinking cursor.** Off leaves the cursor lit.
- **Line numbers.** Off removes the gutter.
- **Event in always-on.** Off hides the event when the screen dims.

Line 3 reads Xiaomi Weather’s packed text and shows its temperature. From any other source it shows the text as received when it is five characters or fewer, such as `28°`, and `temp(null)` otherwise. The face cannot tell which source the line has, so the word `temp` stays whatever is chosen. The event line is fixed to the next calendar event.

To add an app, add it to `tools/udewa_apps.py` with its package and a line glyph, then run `tools/gen-face-icons.py` and `tools/gen-face.py`.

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
| Function names: `date`, `temp`, `batt`, `next`, `at` | `function` |
| Strings: the date, the event | `string` |
| Numbers: temperature, battery | `special` |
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

- Each of the thirteen apps opens from a disc, including the app launcher.
- Layouts with five, three and two shortcuts.
- Tapping the date opens Xiaomi Weather, and tapping the event opens the calendar.
- The watch’s editor: all nine pages open with the right defaults. Turning the crown changes the count through 5, 4, 3 and 2 and each shortcut’s app, and the face follows. The three toggles work. On the Complications page, another source can be chosen for line 3 and Xiaomi Weather chosen back.

The editor is the watch’s own, so some of it cannot be changed from here:

- Each list shows the app’s name only, without its icon. The disc on the face behind it shows the icon.
- The name label sits over the lowest discs.
- The editor closes after about ten seconds without input.

Not yet checked on this layout:

- A day with no event.

An event title long enough to wrap was checked: it runs over three lines and is cut with `...`, losing its closing `")`.

Temperature readings were checked on the watch: decimals, whole numbers, negatives, zero, three digits and a missing reading.
