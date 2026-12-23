#!/bin/sh
# Print an ADB serial for the one connected Xiaomi Watch 2.
# Wireless serials can contain spaces, so read the tab-separated list.
# One watch can be listed several times (by name and by address); those count as one.
set -eu
tab=$(printf '\t')
list="${TMPDIR:-/tmp}/udewa-watch-serial.$$"
adb devices | tail -n +2 | while IFS="$tab" read -r serial state; do
  [ "$state" = "device" ] || continue
  model=$(adb -s "$serial" shell getprop ro.product.model </dev/null | tr -d '\r')
  [ "$model" = "Xiaomi Watch 2" ] || continue
  id=$(adb -s "$serial" shell getprop ro.serialno </dev/null | tr -d '\r')
  printf '%s\t%s\n' "$id" "$serial"
done > "$list"
watches=$(cut -f1 "$list" | sort -u | wc -l | tr -d ' ')
found=$(head -1 "$list" | cut -f2)
rm -f "$list"
if [ "$watches" -ne 1 ]; then
  echo "Connect exactly one Xiaomi Watch 2 over ADB." >&2
  exit 1
fi
printf '%s\n' "$found"
