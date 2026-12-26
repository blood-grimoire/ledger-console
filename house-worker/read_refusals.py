#!/usr/bin/env python3
"""Read the Blood Cartridge house refusal log (FORMAT D).

Claim refusals at the config gate and the replay stage are recorded
by the house Worker in the `bloodcart-refusals` KV namespace
(binding REFUSAL_LOG), ring-capped per network. This tool reads them
back through the Cloudflare API with the same surrogate credential
as deploy.py — the log has no public endpoint, by design.

Usage:
  read_refusals.py [--network mainnet|testnet] [--limit N]

Without --network, both networks' indexes are read. Records print
newest last, as stored. Each record carries the claimed config and
height, the derived configs it was checked against, the reason, the
claimed and replayed results, and the step count with a SHA-256 of
the steps payload — never the steps themselves, never a session,
never a signature.
"""
import json, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
KV_TITLE = "bloodcart-refusals"
LIMIT = 20
NETWORKS = ["mainnet", "testnet"]
if "--limit" in sys.argv:
    LIMIT = int(sys.argv[sys.argv.index("--limit") + 1])
if "--network" in sys.argv:
    NETWORKS = [sys.argv[sys.argv.index("--network") + 1]]

def api(method, path):
    r = urllib.request.Request(BASE + path, method=method)
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return dc.read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {path}:\n{e.read().decode()[:1500]}")

def kv_get(aid, nsid, key):
    path = (f"/accounts/{aid}/storage/kv/namespaces/{nsid}/values/"
            + urllib.parse.quote(key, safe=""))
    r = urllib.request.Request(BASE + path, method="GET")
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.read().decode()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise SystemExit(f"HTTP {e.code} GET kv {key}:\n{e.read().decode()[:1500]}")

def main():
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    res = api("GET", f"/accounts/{aid}/storage/kv/namespaces?per_page=100")
    nsid = None
    for ns in res.get("result") or []:
        if ns.get("title") == KV_TITLE:
            nsid = ns["id"]
    if not nsid:
        print("KV namespace", KV_TITLE, "does not exist yet — no refusal log.")
        return
    for network in NETWORKS:
        raw = kv_get(aid, nsid, "index:" + network)
        keys = json.loads(raw) if raw else []
        print(f"== {network}: {len(keys)} refusal record(s) in the ring ==")
        for key in keys[-LIMIT:]:
            raw_rec = kv_get(aid, nsid, key)
            if raw_rec is None:
                print("  (missing)", key)
                continue
            print(json.dumps(json.loads(raw_rec), indent=1))

if __name__ == "__main__":
    main()
