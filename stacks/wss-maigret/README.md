# wss-maigret — OSINT username-sweeps in Portainer

Maigret-container voor periodieke sweeps van onze eigen handles
(digitale-voetafdruk- en brand-monitoring). Achtergrond: PAC →
`handleiding/security-osint/paper.html` (§Maigret) en
`exposure-baseline.html`. Sweep resultaten bevatten persoonlijke
OSINT-data — ze staan bewust **alleen** op de NAS, niet op PAC.

## Eenmalige setup op de NAS

```sh
mkdir -p /volume1/docker/maigret/reports
cp usernames.txt sweep.sh run-loop.sh /volume1/docker/maigret/
chmod +x /volume1/docker/maigret/*.sh
```

Daarna de stack deployen in Portainer (git-repo `wss-docker`,
map `stacks/wss-maigret`, of compose hieronder plakken).

## Gebruik

**Automatisch:** de container draait ~60s na elke start een sweep en
daarna elke `SWEEP_INTERVAL` seconden (default 604800 = 7 dagen).
`SWEEP_ENABLED=false` in de env zet de auto-modus uit — dan alleen
slapen en handmatig runnen.

**Alle handles handmatig** — Portainer → container `maigret` →
Console → `/bin/sh`:

```sh
sh /opt/maigret/sweep.sh
```

Output: `/volume1/docker/maigret/reports/<datum>/<handle>/`
(`report_<handle>.html`, `.txt`, `.json`).

**Losse handle:**

```sh
maigret <handle> --folderoutput /reports --html
```

**Tips:** `--top-sites 500` beperkt de scope per run (standaard in
sweep.sh; volledige lijst ~3000+ sites). `--tags porn` e.d. filtert
site-categorieën. Hits verifiëren — Maigret geeft false positives op
generieke woorden (`giftcard`, `wss`).

## Fallback: eigen image bouwen

Als `soxoj/maigret` niet pullt: er ligt een `Dockerfile` in deze
stack-map — vervang in de compose `image:`+`entrypoint:` door
`build: .` en redeploy.

## Randvoorwaarden

- Alleen eigen handles en club/business-namen sweepsen — geen
  derden/profiling (zie paper §randvoorwaarden).
- Reports zijn vertrouwelijk (welke accounts waar bestaan) —
  niet verspreiden, niet in PAC-publiceren.
- Periodiek: standaard wekelijks via de run-loop; verlaag frequentie
  naar 1×/kwartaal door `SWEEP_INTERVAL` op 7776000 te zetten.
