#!/usr/bin/env python3
"""Set bloodcart-house Worker secrets through the Cloudflare API.

Values are read in-process from their lab files and PUT as secret_text
bindings. Nothing is printed but names and lengths.

Secrets set:
  XAMAN_API_KEY / XAMAN_API_SECRET — from the lab xaman-app.json
    (~/workspace/blood-deep-dive/cartridge-lab/xaman-app.json).
  SESSION_SECRET — from the lab frontdoor-session-secret.txt
    (mode-600; HMAC key for FORMAT v1.3 house sessions).

Usage: set_secrets.py --write
"""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
WRITE = "--write" in sys.argv
SCRIPT = "bloodcart-house"
LAB = os.path.expanduser("~/workspace/blood-deep-dive/cartridge-lab")

def api(method, path, body=None):
    if method in ("POST", "PUT", "PATCH", "DELETE") and not WRITE:
        raise SystemExit(f"refusing mutating call without --write: {method} {path}")
    r = urllib.request.Request(BASE + path, data=body, method=method)
    if body is not None: r.add_header("Content-Type", "application/json")
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return dc.read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {path}:\n{e.read().decode()[:2000]}")

def main():
    with open(os.path.join(LAB, "xaman-app.json")) as f:
        xaman = json.load(f)
    with open(os.path.join(LAB, "house", "frontdoor-session-secret.txt")) as f:
        session_secret = f.read().strip()
    secrets = {
        "XAMAN_API_KEY": xaman["api_key"],
        "XAMAN_API_SECRET": xaman["api_secret"],
        "SESSION_SECRET": session_secret,
    }
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    print("account:", acct["name"], aid)
    for name, value in secrets.items():
        body = json.dumps({"name": name, "text": value, "type": "secret_text"}).encode()
        res = api("PUT", f"/accounts/{aid}/workers/scripts/{SCRIPT}/secrets", body)
        print(f"secret {name}: set (len {len(value)}), success={res.get('success')}")

if __name__ == "__main__":
    main()
