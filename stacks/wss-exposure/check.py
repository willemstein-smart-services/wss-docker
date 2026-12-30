#!/usr/bin/env python3
# check.py — exposure-check: InternetDB (Shodan, authvrij) + eigen
# TCP-connect-check per target. Draait via run-loop.sh.
#
# Leest /opt/exposure/targets.txt — regels:  type|naam|waarde
#   ip|home|85.145.245.89          -> directe port-check + internetdb
#   domain|willemste.in|willemste.in -> resolve + internetdb (+ headers)
# Regels met # / leeg -> overgeslagen.
#
# Speciaal: 'home' wordt bij elke run vergeleken met het actuele WAN-IP
# (via api.ipify.org) — bij drift: EXPOSURE_WAN_DRIFT + check op
# het ACTUELE ip (stale IP zou anders een vreemde scannen).
#
# Stdout -> Loki ({job="docker", container="exposure"}):
#   EXPOSURE_WAN_IP ip=..                actuele WAN
#   EXPOSURE_WAN_DRIFT configured=.. current=..
#   EXPOSURE_IDB target=X ip=.. ports=".." vulns=N changed=true|false
#                                       new=".." gone=".." (diff t.o.v. vorige run)
#   EXPOSURE_DIRECT target=X open=".." changed=.. new=".." gone=".."
#   EXPOSURE_HEADERS target=X server=.. hsts=true|false csp=true|false
#   EXPOSURE_SUMMARY targets=N duration_s=N
import json, os, socket, ssl, sys, time, urllib.request

LIST = "/opt/exposure/targets.txt"
STATE = "/reports/state"
PORTS = [21,22,53,80,443,554,1883,3000,5000,5001,8080,8081,8096,
         8123,8443,8888,9000,2000,32400,7547,8291,179]
TIMEOUT = 3
os.makedirs(STATE, exist_ok=True)

def load_state(name):
    try: return json.load(open(f"{STATE}/{name}.json"))
    except Exception: return {}

def save_state(name, data):
    json.dump(data, open(f"{STATE}/{name}.json","w"))

def resolve(host):
    try: return socket.gethostbyname(host)
    except Exception: return None

def tcp_open(ip, port):
    try:
        s = socket.create_connection((ip, port), TIMEOUT); s.close(); return True
    except Exception: return False

def internetdb(ip):
    try:
        # default urllib-UA wordt door Shodan geblokkeerd (403) -> eigen UA
        req = urllib.request.Request(f"https://internetdb.shodan.io/{ip}",
            headers={"User-Agent": "wss-exposure-check"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        if "404" in str(e): return {}   # 'No information available'
        return None

def http_headers(host):
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(f"https://{host}/", method="HEAD",
            headers={"User-Agent":"wss-exposure-check"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
            h = {k.lower(): v for k, v in r.headers.items()}
            return {"server": h.get("server",""),
                    "hsts": "strict-transport-security" in h,
                    "csp": "content-security-policy" in h,
                    "xfo": "x-frame-options" in h,
                    "nosniff": h.get("x-content-type-options","")}
    except Exception:
        return None

def wan_ip():
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=8) as r:
            return r.read().decode().strip()
    except Exception: return None

targets = []
for line in open(LIST):
    line = line.strip()
    if not line or line.startswith("#"): continue
    t, name, val = line.split("|", 2)
    targets.append((t.strip(), name.strip(), val.strip()))

t0 = time.time()
wan = wan_ip()
if wan: print(f"EXPOSURE_WAN_IP ip={wan}", flush=True)

for t, name, val in targets:
    ip = resolve(val) if t == "domain" else val
    # WAN-drift: 'home' -> check actuele ip i.p.v. stale config
    if name == "home" and wan and ip != wan:
        print(f"EXPOSURE_WAN_DRIFT configured={ip} current={wan}", flush=True)
        ip = wan
    if not ip:
        print(f"EXPOSURE_DIRECT target={name} error=resolve_failed", flush=True)
        continue

    # --- InternetDB (Shodan) + diff vs vorige run
    idb = internetdb(ip)
    if idb is None:
        print(f"EXPOSURE_IDB target={name} ip={ip} error=fetch_failed", flush=True)
    else:
        ports = sorted(idb.get("ports", []))
        vulns = sorted(idb.get("vulns", []))
        # cpe:/a:vendor:product -> product-namen (dedupe)
        sw = sorted({c.replace("cpe:/a:", "").split(":")[-1]
                     for c in idb.get("cpes", [])})
        prev = load_state(f"idb_{name}").get("ports", [])
        new = sorted(set(ports) - set(prev)); gone = sorted(set(prev) - set(ports))
        changed = bool(new or gone) if prev else False
        save_state(f"idb_{name}", {"ports": ports, "ts": int(time.time())})
        print(f'EXPOSURE_IDB target={name} ip={ip} ports="{",".join(map(str,ports))}" '
              f'vulns={len(vulns)} software="{",".join(sw)}" '
              f'changed={str(changed).lower()} '
              f'new="{",".join(map(str,new))}" gone="{",".join(map(str,gone))}"', flush=True)
        # per-CVE regels -> CVE-tabel in Grafana. owner: 'self' =
        # eigen infra (fix zelf), 'hoster' = shared-hosting-stack
        # (niet zelf oplosbaar -> hoster-ticket bij toename)
        owner = "self" if (name == "home" or t == "ip") else "hoster"
        for v in vulns:
            print(f"EXPOSURE_CVE target={name} cve={v} owner={owner}", flush=True)

    # --- eigen TCP-check (alleen voor ip/home — domeinen zijn shared hosting)
    if name == "home" or t == "ip":
        open_ports = [p for p in PORTS if tcp_open(ip, p)]
        prev = load_state(f"direct_{name}").get("ports", [])
        new = sorted(set(open_ports) - set(prev)); gone = sorted(set(prev) - set(open_ports))
        changed = bool(new or gone) if prev else False
        save_state(f"direct_{name}", {"ports": open_ports, "ts": int(time.time())})
        print(f'EXPOSURE_DIRECT target={name} open="{",".join(map(str,open_ports))}" '
              f'changed={str(changed).lower()} new="{",".join(map(str,new))}" '
              f'gone="{",".join(map(str,gone))}"', flush=True)

    # --- HTTPS headers (domeinen)
    if t == "domain":
        hh = http_headers(val)
        if hh:
            print(f'EXPOSURE_HEADERS target={name} server="{hh["server"]}" '
                  f'hsts={str(hh["hsts"]).lower()} csp={str(hh["csp"]).lower()} '
                  f'xfo={str(hh["xfo"]).lower()} nosniff="{hh["nosniff"]}"', flush=True)
        else:
            print(f"EXPOSURE_HEADERS target={name} error=fetch_failed", flush=True)

dur = int(time.time() - t0)
print(f"EXPOSURE_SUMMARY targets={len(targets)} duration_s={dur}", flush=True)
