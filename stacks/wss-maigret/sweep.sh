#!/bin/sh
# sweep.sh — draai Maigret over alle handles uit usernames.txt
# Aanroepen via: Portainer -> maigret -> Console ->
#   sh /opt/maigret/sweep.sh
# of op de NAS:  docker exec maigret sh /opt/maigret/sweep.sh
# Output: /reports/<YYYY-MM-DD>/<handle>/ (html + txt + json per handle)
set -u
LIST=/opt/maigret/usernames.txt
OUT=/reports/$(date +%Y-%m-%d)
mkdir -p "$OUT"

while IFS= read -r u; do
    # comments/lege regels overslaan
    case "$u" in ''|\#*) continue;; esac
    echo "=== sweep: $u ==="
    maigret "$u" --top-sites 500 --timeout 15 --no-recursion \
        --folderoutput "$OUT/$u" --html --txt \
        2>&1 | tail -8
done < "$LIST"
echo "=== klaar — reports in $OUT ==="
