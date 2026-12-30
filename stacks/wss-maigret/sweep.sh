#!/bin/sh
# sweep.sh — draai Maigret over alle handles uit usernames.txt
# Aanroepen: automatisch via run-loop.sh, of handmatig via
# Portainer -> maigret -> Console ->  sh /opt/maigret/sweep.sh
# of op de NAS:  docker exec maigret sh /opt/maigret/sweep.sh
#
# Output (twee kanalen):
#   1) bestanden: /reports/<YYYY-MM-DD>/<handle>/ (html + txt)
#   2) stdout: MAIGRET_SWEEP-regels per handle + MAIGRET_HIT per
#      gevonden site + MAIGRET_SUMMARY-regel per run -> landen via
#      docker logs in de Loki-pipeline; filter in Grafana op:
#      {container="maigret"} |= "MAIGRET_"
set -u
LIST=/opt/maigret/usernames.txt
OUT=/reports/$(date +%Y-%m-%d)
TMP=/tmp/maigret_last.log
mkdir -p "$OUT"

T0=$(date +%s)
TOTAL=0
N_HANDLES=0
N_FAIL=0

while IFS= read -r u; do
    # comments/lege regels overslaan
    case "$u" in ''|\#*) continue;; esac
    N_HANDLES=$((N_HANDLES+1))
    echo "=== sweep: $u ==="
    if maigret "$u" --top-sites 500 --timeout 15 --no-recursion \
        --folderoutput "$OUT/$u" --html --txt > "$TMP" 2>&1; then
        n=$(grep -o "returned [0-9]*" "$TMP" | tail -1 | grep -o "[0-9]*" || true)
        n=${n:-0}
        TOTAL=$((TOTAL+n))
        # stdout-regel -> Loki (key=value zodat Grafana kan parsen)
        echo "MAIGRET_SWEEP handle=$u hits=$n report=$OUT/$u/"
        # per-site hits -> Loki als MAIGRET_HIT (handle->sites dropdown
        # in Grafana). '[+] Site: URL'-regels; \r->\n voor progress-bars
        tr '\r' '\n' < "$TMP" | sed -n 's/^\[+\] \([^:]*\): \(http[^ ]*\).*/\1|\2/p' | \
        while IFS='|' read -r site url; do
            [ -n "$site" ] && echo "MAIGRET_HIT handle=$u site=\"$site\" url=$url"
        done
    else
        N_FAIL=$((N_FAIL+1))
        echo "MAIGRET_SWEEP handle=$u hits=-1 status=failed"
        tail -8 "$TMP"
    fi
done < "$LIST"

DUR=$(( $(date +%s) - T0 ))
echo "MAIGRET_SUMMARY handles=$N_HANDLES hits_total=$TOTAL failed=$N_FAIL duration_s=$DUR out=$OUT"
echo "=== klaar — reports in $OUT ==="
