#!/bin/sh
# Connect ADB to the watch when ADB's own discovery does not find it.
# Looks up the wireless debugging service with dns-sd and connects by address.
set -eu
if sh "$(dirname "$0")/watch-serial.sh" >/dev/null 2>&1; then exit 0; fi
names=$( (dns-sd -B _adb-tls-connect._tcp local. & pid=$!; sleep 4; kill $pid) 2>/dev/null | awk '/Add/ { sub(/.*_adb-tls-connect\._tcp\. +/, ""); print }')
[ -n "$names" ] || { echo "No watch is advertising wireless debugging." >&2; exit 1; }
echo "$names" | while IFS= read -r name; do
  target=$( (dns-sd -L "$name" _adb-tls-connect._tcp local. & pid=$!; sleep 3; kill $pid) 2>/dev/null | sed -n 's/.*can be reached at \(.*\)\.:\([0-9]*\) .*/\1 \2/p' | head -1)
  [ -n "$target" ] || continue
  host=${target% *}; port=${target#* }
  ip=$(dscacheutil -q host -a name "$host" | awk '/ip_address/ { print $2; exit }')
  [ -n "$ip" ] && adb connect "$ip:$port" >/dev/null 2>&1 || true
done
sleep 2
sh "$(dirname "$0")/watch-serial.sh" >/dev/null
