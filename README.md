# Udewa

A Wear OS watch face in [Ma no Iro](https://github.com/ken-kuro/ma-no-iro), drawn as an editor buffer: the time, the date, the temperature, the battery and your next event as lines of code.

| 黒紫 Kuromurasaki | 白緑 Byakuroku | Always-on |
| --- | --- | --- |
| ![Kuromurasaki](face/screenshots/kuromurasaki.png) | ![Byakuroku](face/screenshots/byakuroku.png) | ![Always-on](face/screenshots/kuromurasaki-ambient.png) |

Built for and tested on a Xiaomi Watch 2 (Wear OS, API 34, 466 × 466 round display). It needs no phone app.

## The design

- **A buffer, not a dial.** Line 1 is the time on the current-line band. Lines 2 to 4 are calls: `date("Wed 23 Dec")`, `temp(28.5) batt(86)`, and `next("title")` with `at("time")` for the next calendar event. A missing value reads `null`.
- **One point of attention.** Ma no Iro keeps its seed colour for the cursor, so the cursor after the time is the only vivid thing on the face. It blinks with the seconds.
- **Shortcuts on the edge.** Up to five discs sit on a rail along the lower arc, where a thumb reaches them. Each opens an app and carries a line icon drawn in the palette, so every shortcut looks the same whatever the app.
- **Lines that open things.** Tapping the date or the temperature opens the weather app. Tapping the event opens the calendar.
- **Always-on in ink.** When the screen dims, the ground goes black, colour drops to two steps of ink, the cursor and shortcuts leave, and the text moves to the middle of the screen.

The design was agreed as mockups before it was built. Open [design/faces.html](design/faces.html) in a browser to see every mode, the event at different lengths, the shortcut layouts and the setup pages.

## Settings

Long-press the face and open its settings.

- **Flavor:** Kuromurasaki or Byakuroku.
- **Shortcuts:** 5, 4, 3 or 2 discs.
- **Shortcut 1 to 5:** the app for each disc, from thirteen: Play Store, Shazam, YouTube Music, Maps, Wallet, App launcher, Recorder, Compass, SoundCloud, Gmail, Keep, Messages and Camera.
- **Blinking cursor, Line numbers, Event in always-on:** on or off.

## How it is built

The face uses the [Watch Face Format](https://developer.android.com/training/wearables/wff): it is an APK of resources with no code, so the watch’s own runtime draws it.

- `tools/gen-face.py` writes the face’s XML and strings from Ma no Iro’s `palette.json`. No colour is typed by hand, and `--check` fails if the committed face no longer matches the palette.
- `tools/udewa_apps.py` is the one table of shortcut apps: name, package and icon glyph.
- `tools/gen-face-icons.py` renders those glyphs to the white images the face tints.
- `tools/gen-design-board.py` writes the mockups from the same table.

The generators expect Ma no Iro checked out at `../design-system/ma-no-iro`, or a path given with `--palette`. The generated files are committed, so building does not need it.

## Install

You need Java 17, the Android SDK (platform 34) and a watch connected over ADB.

    sh tools/face-install.sh

This builds the face, installs it and makes it the active face. See the [face notes](face/README.md) for customizing, removing, adding an app and what has been checked on the watch.

## Limits

- The temperature comes from Xiaomi Weather by default, and the shortcut targets include Xiaomi’s own apps. On another watch, choose another source for the temperature line in the face’s settings; some shortcuts will not open.
- The layout is made for a 466 × 466 round display.
- The face is not in the Play Store. You build and install it yourself.

## Licence

MIT, see [LICENSE](LICENSE). JetBrains Mono is under the SIL Open Font License, see [face/FONT-LICENSE.txt](face/FONT-LICENSE.txt).
