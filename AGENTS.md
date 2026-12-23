# Udewa: notes for coding agents

Udewa is a Wear OS watch face in the Ma no Iro palette, drawn as an editor buffer. It is a Watch Face Format face: an APK of resources with no code. Everything in it is generated from a few tables, so most changes are a table edit and a rebuild.

## Layout

| Path | What it is |
| --- | --- |
| `tools/udewa_apps.py` | `APPS`: each shortcut app (name, launch target, icon glyph). `SETS`: the rows of shortcuts the wearer chooses between. |
| `tools/udewa_readings.py` | `READINGS`: each reading (word, source, sample, when it has a value, what a tap opens). `READING_SETS`: what lines 3 and 4 show. |
| `tools/gen-face.py` | Writes the face from the tables and Ma no Iro's `palette.json`. `--check` fails if the committed face is out of date. |
| `tools/gen-face-icons.py` | Renders the glyphs in `APPS` to the white PNGs the face tints. Needs Chrome. |
| `tools/gen-design-board.py` | Writes `design/faces.html`, mockups from the same tables. |
| `tools/watch-survey.sh` | Lists a connected watch's model, display, launchable apps and data sources. Reads only. |
| `tools/face-install.sh` | Builds, installs and activates the face. `release` installs the signed build. |
| `face/` | The Android module. `face/README.md` has the colour roles and what was checked on the watch. |

Never edit these by hand; they are generated: `face/src/main/res/raw/watchface.xml`, `face/src/main/res/values/strings.xml`, `face/src/main/res/drawable-nodpi/ic_*.png`, `design/faces.html`.

## Rules

- Every colour comes from `palette.json`. The one exception is the always-on ground, `#000000`. Do not type a hex value into the generator.
- The generators expect Ma no Iro at `../design-system/ma-no-iro` or a path given with `--palette`. Without it, change tables only if you can also get the palette; the generated files cannot be rebuilt otherwise.
- Agree a visual change with the owner as a mockup in `design/faces.html` before building it.
- Keep the watch's settings short. Choices belong in the tables as sets, not as more settings pages.

## Rebuild Udewa for another watch

1. Connect the watch over ADB and run `sh tools/watch-survey.sh`. Note the display size, the launchable apps and the data sources.
2. **Shortcuts.** For each app the owner wants, make sure `APPS` has an entry whose target is a package, or `package/activity`, from the survey. Remove entries for apps the watch lacks. A new app needs a line glyph on a 24 unit grid, stroke only, in the style of the others. Then edit `SETS`: two to five apps each, the first set is the default.
3. **Readings.** `[BATTERY_PERCENT]`, `[STEP_COUNT]` and `[HEART_RATE]` are built into the format and need nothing from the watch. A reading can also come from an app's data source in the survey, given as `package/service`; its short text is shown as received when it is six characters or fewer, so it suits sources that send a plain number, as Mi Fitness's calories and standing hours do. Find out what a source sends before relying on it; do not guess its format. The temperature is the exception: `XIAOMI_WEATHER` in `gen-face.py` sends packed text, read by the expressions under "Xiaomi Weather reading". On a watch without Xiaomi Weather, either drop `temp` from `READING_SETS`, or give it that watch's weather source as an ordinary `package/service` reading. Set what each reading opens to an app on the watch, then edit `READING_SETS`: one app-sourced reading a line at most, and every line within 21 characters at its widest values.
4. **Display.** The layout is for a 466 x 466 round display (`SIZE` in `gen-face.py`). Another size needs the positions reworked and a mockup first.
5. Run `python3 tools/gen-face-icons.py` if glyphs changed, then `python3 tools/gen-face.py` and `python3 tools/gen-design-board.py`.
6. Change `applicationId` and `namespace` in `face/build.gradle.kts` if the owner will publish their own build.
7. Run `sh tools/face-install.sh` and check the face on the watch: each set in the editor, a tap on a disc, always-on mode.

## Checking on a watch

- Java 17 and Android SDK platform 34 are needed. `./gradlew :face:assembleDebug` builds without a watch.
- Saved settings survive an update. A changed default shows only after `adb uninstall` and a fresh install, and that resets the owner's settings, so say so first.
- A debug build and a release build are signed differently. One must be uninstalled before the other installs.
- Do not force-stop `com.google.wear.watchface.runtime`; the watch falls back to another face. Re-set the face with the broadcast in `tools/face-install.sh`.
- The watch's editor closes after about ten seconds without input, and reopens on the page it was left on.
- A `ListConfiguration` nested inside another list's options leaves a stale layout when the outer value changes. Draw each list once and move parts with a `Transform` or a `Condition` on `[CONFIGURATION.id] == "value"` instead.
- A slot's bounding box must cover everything it draws, including the always-on copy, which sits lower and to the right.
- Where tap areas overlap, the one later in the file wins, and a `Launch` area beats a slot beneath it. A slot placed inside a list option took taps but drew nothing; keep slots at the top level and switch what they draw with a list inside them.
- Never enter the watch's PIN or pattern, and do not handle the release key's password. The owner signs release builds with their own `keystore.properties`.
