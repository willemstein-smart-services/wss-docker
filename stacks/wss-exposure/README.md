# wss-exposure — periodieke externe-exposure-check

Wekelijkse check of onze externe footprint verandert: welke poorten
staan open, welke CVE's tagt Shodan, kloppen de security-headers van
de sites. Gestructureerde regels → Loki → Grafana.
Achtergrond: PAC → `handleiding/security-osint/exposure-baseline.html`.

## Wat het doet (per run, default wekelijks)

1. **WAN-drift**: actuele publiek IP (api.ipify.org) vs. `home` in
   targets.txt — bij wijziging `EXPOSURE_WAN_DRIFT` + check op het
   actuele IP (anders scannen we een vreemde).
2. **InternetDB** (authvrije Shodan-endpoint): poorten, vulns-aantal,
   hostnames per target — diff t.o.v. vorige run.
3. **Eigen TCP-connect-check** op 'home' (~20 poorten) — de directe
   probe die de ZyXEL-exposure zichtbaar maakte toen Shodan nog
   niets geïndexeerd had.
4. **HTTPS-headers** per domein: server-banner, HSTS, CSP,
   X-Frame-Options, nosniff.

## Eenmalige setup op de NAS

```sh
mkdir -p /volume1/docker/exposure/state
cp targets.txt check.py run-loop.sh /volume1/docker/exposure/
chmod +x /volume1/docker/exposure/*.sh
```

Daarna stack deployen (git-repo `wss-docker`, `stacks/wss-exposure`).

## Handmatig draaien

```sh
docker exec exposure python3 /opt/exposure/check.py
```

## Log-regels -> Grafana (Loki `{job="docker", container="exposure"}`)

```
EXPOSURE_WAN_IP ip=85.145.245.89
EXPOSURE_WAN_DRIFT configured=85.145.245.89 current=...
EXPOSURE_IDB target=home ip=.. ports=".." vulns=0 software=".." changed=false new="" gone=""
EXPOSURE_CVE target=csm-volleybal.nl cve=CVE-2024-1234 owner=hoster
EXPOSURE_DIRECT target=home open="53,80,443,5000" changed=false new="" gone=""
EXPOSURE_HEADERS target=csm server="LiteSpeed" hsts=true csp=false ...
EXPOSURE_SUMMARY targets=4 duration_s=42
```

`changed=true` op IDB of DIRECT = iets nieuws aan het internet —
onderzoeken. Dashboard: "WSS Exposure" in de WSS-folder —
`target`-dropdown → CVE-tabel met NVD-links; `owner=self` = zelf
fixen, `owner=hoster` = shared-hosting-stack (ticket bij de hoster,
niet zelf oplosbaar).

## Randvoorwaarden

- Alleen eigen assets in targets.txt — de directe check is
  TCP-connect, geen scan; maar hou 'm op eigen infra.
- Shodan `oss`-plan: InternetDB dekt ports/vulns/hostnames. Volledige
  `/shodan/host` lookups + Monitor = Membership ($49) — upgrade-pad.
- WAN-IP van thuis is semi-statisch; drift wordt automatisch gepakt
  (EXPOSURE_WAN_DRIFT + check op actuele IP).
