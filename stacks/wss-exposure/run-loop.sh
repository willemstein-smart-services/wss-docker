#!/bin/sh
# run-loop.sh — entrypoint: na start (korte delay) periodiek check.py
# Interval via env SWEEP_INTERVAL (seconden, default 7d).
# SWEEP_ENABLED=false -> alleen slapen (manual mode).
set -u
: "${SWEEP_INTERVAL:=604800}"
: "${SWEEP_START_DELAY:=90}"
: "${SWEEP_ENABLED:=true}"

sleep "$SWEEP_START_DELAY"
while true; do
    if [ "$SWEEP_ENABLED" = "true" ]; then
        echo "[run-loop] $(date) — exposure-check gestart"
        python3 /opt/exposure/check.py || echo "[run-loop] check faalde"
        echo "[run-loop] volgende check over ${SWEEP_INTERVAL}s"
    fi
    sleep "$SWEEP_INTERVAL"
done
