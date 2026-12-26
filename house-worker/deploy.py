#!/usr/bin/env python3
"""Deploy the Blood Cartridge house Worker (bloodcart-house).

Follows the Cloudflare pattern of ~/workspace/bloodgrimoire-site/deploy.py
(surrogate credential via dynamic_credentials, multipart module upload).

Usage:
  deploy.py --write [--network testnet|mainnet] [--route]

  --network  value of the NETWORK plain-text binding (the deployment's
             default profile; requests may override per call).
  --route    also attach the house.bloodgrimoire.com custom domain.

Secrets are set separately by set_secrets.py; this script never reads
or carries a seed.
"""
import io, json, os, sys, urllib.error, urllib.request, uuid
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
WRITE = "--write" in sys.argv
ROUTE = "--route" in sys.argv
NETWORK = "testnet"
if "--network" in sys.argv:
    NETWORK = sys.argv[sys.argv.index("--network") + 1]
SCRIPT = "bloodcart-house"
HOSTNAME = "house.bloodgrimoire.com"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")

def api(method, path, body=None, ctype="application/json"):
    if method in ("POST", "PUT", "PATCH", "DELETE") and not WRITE:
        raise SystemExit(f"refusing mutating call without --write: {method} {path}")
    r = urllib.request.Request(BASE + path, data=body, method=method)
    if body is not None: r.add_header("Content-Type", ctype)
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return dc.read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {path}:\n{e.read().decode()[:2500]}")

def multipart(fields, files):
    b = uuid.uuid4().hex; buf = io.BytesIO()
    for name, value, ctype in fields:
        buf.write(f"--{b}\r\n".encode()); buf.write(f'Content-Disposition: form-data; name="{name}"\r\n'.encode())
        if ctype: buf.write(f"Content-Type: {ctype}\r\n".encode())
        buf.write(b"\r\n"); buf.write(value if isinstance(value, bytes) else value.encode()); buf.write(b"\r\n")
    for name, filename, value, ctype in files:
        buf.write(f"--{b}\r\n".encode()); buf.write(f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode())
        buf.write(f"Content-Type: {ctype}\r\n".encode()); buf.write(b"\r\n"); buf.write(value); buf.write(b"\r\n")
    buf.write(f"--{b}--\r\n".encode())
    return buf.getvalue(), f"multipart/form-data; boundary={b}"

KV_TITLE = "bloodcart-refusals"

def ensure_kv_namespace(aid):
    """The refusal log's KV namespace (FORMAT D): find it by title,
    create it on a --write deploy when missing. Returns its id, or
    None when it does not exist and this run may not create it (the
    Worker tolerates an unbound REFUSAL_LOG — logging is durable
    only once the namespace exists)."""
    res = api("GET", f"/accounts/{aid}/storage/kv/namespaces?per_page=100")
    for ns in res.get("result") or []:
        if ns.get("title") == KV_TITLE:
            return ns["id"]
    if not WRITE:
        print("KV namespace", KV_TITLE, "not found; not creating without --write")
        return None
    res = api("POST", f"/accounts/{aid}/storage/kv/namespaces",
              json.dumps({"title": KV_TITLE}).encode())
    ns = res.get("result") or {}
    print("KV namespace created:", KV_TITLE, ns.get("id"))
    return ns.get("id")

WASM_PATH = os.path.expanduser(
    "~/workspace/grimoire-chapters/bloodhook-defense/dist/game.wasm")
# At deploy time gamewasm.js is a shim re-exporting the uploaded
# game.wasm module: Cloudflare forbids WebAssembly compilation from
# bytes at runtime, so the core must be bound as a bundle module.
GAMEWASM_SHIM = b'import m from "./game.wasm";\nexport const GAME_WASM = m;\n'

def main():
    files = []
    for fname in ("worker.js", "xrpl.js"):
        with open(os.path.join(SRC, fname), "rb") as f:
            files.append((fname, fname, f.read(), "application/javascript+module"))
    files.append(("gamewasm.js", "gamewasm.js", GAMEWASM_SHIM,
                  "application/javascript+module"))
    with open(WASM_PATH, "rb") as f:
        files.append(("game.wasm", "game.wasm", f.read(), "application/wasm"))
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    print("account:", acct["name"], aid)
    bindings = [{"name": "NETWORK", "type": "plain_text", "text": NETWORK}]
    kv_id = ensure_kv_namespace(aid)
    if kv_id:
        bindings.append({"name": "REFUSAL_LOG", "type": "kv_namespace",
                         "namespace_id": kv_id})
        print("REFUSAL_LOG bound to KV namespace", KV_TITLE, kv_id)
    meta = json.dumps({
        "main_module": "worker.js",
        "compatibility_date": "2025-01-01",
        "bindings": bindings,
    })
    body, ctype = multipart([("metadata", meta, "application/json")], files)
    res = api("PUT", f"/accounts/{aid}/workers/scripts/{SCRIPT}", body, ctype)
    print("worker upload success:", res.get("success"), "| NETWORK =", NETWORK)
    # workers.dev test route
    res = api("POST", f"/accounts/{aid}/workers/scripts/{SCRIPT}/subdomain",
              json.dumps({"enabled": True}).encode())
    print("workers.dev enabled:", res.get("success"))
    sub = api("GET", f"/accounts/{aid}/workers/subdomain")["result"]["subdomain"]
    print("workers.dev URL: https://%s.%s.workers.dev" % (SCRIPT, sub))
    if ROUTE:
        res = api("PUT", f"/accounts/{aid}/workers/domains",
                  json.dumps({"hostname": HOSTNAME, "service": SCRIPT,
                              "environment": "production"}).encode())
        print("domain", HOSTNAME, "->", res.get("success"),
              (res.get("result") or {}).get("hostname"))

if __name__ == "__main__":
    main()
