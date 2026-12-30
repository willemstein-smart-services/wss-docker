#!/bin/sh
# run-loop.sh — container-entrypoint: na start (korte delay) periodiek
# de sweep draaien. Interval via env SWEEP_INTERVAL (seconden,
# default 7 dagen). SWEEP_ENABLED=false -> alleen slapen (manual mode).
# De eerste run start ~60s na container-start; elke redeploy triggert
# dus ook een sweep — bewust: houdt de voetafdruk vers na wijzigingen.
set -u
: "${SWEEP_INTERVAL:=604800}"
: "${SWEEP_START_DELAY:=60}"
: "${SWEEP_ENABLED:=true}"

sleep "$SWEEP_START_DELAY"
while true; do
    if [ "$SWEEP_ENABLED" = "true" ]; then
        echo "[run-loop] $(date) — sweep gestart"
        sh /opt/maigret/sweep.sh || echo "[run-loop] sweep faalde"
        echo "[run-loop] volgende sweep over ${SWEEP_INTERVAL}s"
    fi
    sleep "$SWEEP_INTERVAL"
done
