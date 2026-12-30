# wss-maigret — OSINT username-sweeps in Portainer

Maigret-container voor periodieke sweeps van onze eigen handles
(digitale-voetafdruk- en brand-monitoring). Achtergrond: PAC →
`handleiding/security-osint/paper.html` (§Maigret) en
`exposure-baseline.html`. Sweep resultaten bevatten persoonlijke
OSINT-data — ze staan bewust **alleen** op de NAS, niet op PAC.

## Eenmalige setup op de NAS

```sh
mkdir -p /volume1/docker/maigret/reports
cp usernames.txt sweep.sh /volume1/docker/maigret/
chmod +x /volume1/docker/maigret/sweep.sh
```

Daarna de stack deployen in Portainer (git-repo `wss-docker`,
map `stacks/wss-maigret`, of compose hieronder plakken).

## Gebruik

**Alle handles in één keer** — Portainer → container `maigret` →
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

Als `soxoj/maigret` niet pullt, bouw lokaal een image:

```dockerfile
FROM python:3.12-slim
RUN pip install --no-cache-dir maigret==0.6.7
ENTRYPOINT ["sleep","infinity"]
```

als `Dockerfile` in `/volume1/docker/maigret/` en in de compose
`image:`/`entrypoint:` vervangen door `build: /volume1/docker/maigret`.

## Randvoorwaarden

- Alleen eigen handles en club/business-namen sweepsen — geen
  derden/profiling (zie paper §randvoorwaarden).
- Reports zijn vertrouwelijk (welke accounts waar bestaan) —
  niet verspreiden, niet in PAC-publiceren.
- Periodiek draaien: 1×/kwartaal volstaat (via Portainer-console
  of NAS-cron `docker exec maigret sh /opt/maigret/sweep.sh`).
