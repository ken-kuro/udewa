#!/bin/sh
# Build the Udewa face and install it on the watch, then make it the active face.
# Selects the watch by model so the phone is never touched. Needs Java 17.
set -eu
cd "$(dirname "$0")/.."
serial=$(sh tools/watch-serial.sh)
python3 tools/gen-face.py --check
./gradlew -q :face:assembleDebug --console=plain
adb -s "$serial" install -r face/build/outputs/apk/debug/face-debug.apk
adb -s "$serial" shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE \
  --es operation set-watchface --es watchFaceId dev.udewa.face
