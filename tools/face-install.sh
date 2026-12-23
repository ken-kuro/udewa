#!/bin/sh
# Build the Udewa face and install it on the watch, then make it the active face.
# Selects the watch by model so the phone is never touched. Needs Java 17.
# Pass "release" to install the signed release build; the default is the debug build.
set -eu
cd "$(dirname "$0")/.."
variant=${1:-debug}
case "$variant" in
  debug) task=assembleDebug; apk=face/build/outputs/apk/debug/face-debug.apk ;;
  release) task=assembleRelease; apk=face/build/outputs/apk/release/face-release.apk ;;
  *) echo "usage: $0 [debug|release]" >&2; exit 2 ;;
esac
serial=$(sh tools/watch-serial.sh)
python3 tools/gen-face.py --check
./gradlew -q ":face:$task" --console=plain
[ -f "$apk" ] || { echo "No signed release build. Create keystore.properties first; see face/README.md." >&2; exit 1; }
adb -s "$serial" install -r "$apk"
adb -s "$serial" shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE \
  --es operation set-watchface --es watchFaceId io.github.kenkuro.udewa
