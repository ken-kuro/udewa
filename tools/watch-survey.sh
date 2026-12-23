#!/bin/sh
# Describe the connected watch: what a rebuild of Udewa for it needs to know.
# Prints the model, display and Wear OS version, the apps a shortcut could open,
# and the data sources apps offer to watch faces. Reads only; changes nothing.
set -eu
serial=${1:-$(adb devices | awk 'NR > 1 && $2 == "device" { print $1; exit }')}
[ -n "$serial" ] || { echo "No device on ADB. Pass a serial, or connect the watch." >&2; exit 1; }
sh_() { adb -s "$serial" shell "$1" </dev/null | tr -d '\r'; }

echo "## Watch"
echo "model:    $(sh_ 'getprop ro.product.model')"
echo "android:  $(sh_ 'getprop ro.build.version.release') (API $(sh_ 'getprop ro.build.version.sdk'))"
echo "display:  $(sh_ 'wm size' | sed 's/.*: //'), density $(sh_ 'wm density' | sed 's/.*: //')"
echo
echo "## Apps a shortcut could open (package/activity)"
sh_ 'cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER' | grep / | sed 's/^ *//' | sort
echo
echo "## Data sources offered to watch faces (package/service)"
sh_ 'cmd package query-services --brief -a android.support.wearable.complications.ACTION_COMPLICATION_UPDATE_REQUEST' | grep / | sed 's/^ *//' | sort
