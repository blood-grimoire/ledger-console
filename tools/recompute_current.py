"""Recomputation of the character sheet for the CURRENT live format.

The frozen reader beside this file (tools/recompute.py) reads the
pre-settlement format: encrypted trails (v1.1/v1.2 shape) whose records
it decrypts with a lab-held signature. The live House has issued
plaintext trails since FORMAT v1.3, settlement entries since Amendment
E, and credential entries since v1.5. This reader reads those trails.

It mirrors the House's own derivation (house-worker deriveSheet:
FORMAT s.6 + A1/A2 + settlement E4 + credential G2) from the public
ledger alone: it scans the HOUSE accounts' histories for BLOODCART/1
entries addressed to the player, in ledger order, across the current
house and any previous house accounts, verifies the hash chain, and
derives the sheet. No key, no signature, no House call is involved in
the derivation; the demonstration mode compares the result against
the House's /sheet answer field for field.

Unknown entries — the named semantics (COMPATIBILITY.md):
  A record whose "kind" is not "game", or whose "type" is not one of
  the types this reader knows, REFUSES the trail:
      UNKNOWN type=<t> at seq <n>
  The reader never skips an entry it does not understand: a skipped
  entry could carry xp or stat effects, and a sheet derived past it
  would be a misread presented as a reading. (The House's deriveSheet
  currently passes unknown types through, counting only their data.xp;
  the divergence is deliberate and is recorded in COMPATIBILITY.md —
  on every trail that exists today the two agree field for field,
  because no unknown type has ever been issued.)

Usage:
  recompute_current.py <player-address> [--network mainnet|testnet]
                       [--rpc URL] [--house ADDR]... [--json]
  recompute_current.py --demo
      Derive Terramike (mainnet), Ace and Vector (testnet) from the
      ledger and compare each field against the House /sheet answer.
"""
import hashlib
import json
import sys
import urllib.request

MEMO_TYPE_HEX = "424C4F4F44434152542F31"  # "BLOODCART/1" in hex
ZERO_PREV = "0" * 64
STATS = ["STR", "DEX", "VIT", "INT", "WIS", "LUK"]
KNIGHT_BASE = {"STR": 10, "DEX": 6, "VIT": 9, "INT": 4, "WIS": 5, "LUK": 5}
CLASS_PER = {
    "Knight": {"STR": 2, "DEX": 1, "VIT": 2, "INT": 0, "WIS": 1, "LUK": 0},
    "Rogue": {"STR": 1, "DEX": 2, "VIT": 1, "INT": 0, "WIS": 1, "LUK": 1},
    "Mage": {"STR": 0, "DEX": 1, "VIT": 1, "INT": 2, "WIS": 2, "LUK": 0},
    "Cleric": {"STR": 1, "DEX": 1, "VIT": 1, "INT": 1, "WIS": 2, "LUK": 0},
}
CLASS_BAND = {
    "Knight": {"STR": (12, 17), "DEX": (5, 9), "VIT": (11, 16), "INT": (3, 6), "WIS": (5, 9), "LUK": (4, 8)},
    "Rogue": {"STR": (8, 13), "DEX": (13, 18), "VIT": (7, 11), "INT": (5, 9), "WIS": (6, 10), "LUK": (10, 15)},
    "Mage": {"STR": (4, 7), "DEX": (7, 11), "VIT": (6, 10), "INT": (13, 18), "WIS": (10, 14), "LUK": (5, 9)},
    "Cleric": {"STR": (7, 11), "DEX": (5, 9), "VIT": (9, 13), "INT": (8, 12), "WIS": (12, 17), "LUK": (6, 10)},
}
CLASS_ABILITY = {"Knight": "Bulwark", "Rogue": "Shadowstep", "Mage": "Ember", "Cleric": "Mend"}

# The types this reader knows, by the FORMAT version that introduced
# each. Anything else refuses the trail (see the module docstring).
KNOWN_TYPES = {
    "genesis": "v1.0", "xp_gain": "v1.0", "level_grant": "v1.0",
    "boss_kill": "v1.0", "item_found": "v1.0", "checkpoint": "v1.0",
    "settlement": "Amendment E (v1.3 era)", "credential": "v1.5",
}
KNOWN_KINDS = {"game"}

NETWORKS = {
    "mainnet": {
        "rpc": "https://s1.ripple.com:51234",
        "houses": ["r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx"],
    },
    "testnet": {
        "rpc": "https://s.altnet.rippletest.net:51234",
        "houses": ["rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5",
                   "rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB"],
    },
}
HOUSE_URL = "https://house.bloodgrimoire.com"


def rpc(url, method, params):
    body = json.dumps({"method": method, "params": [params]}).encode("utf-8")
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["result"]


def fetch_house_entries(rpc_url, house, player):
    """BLOODCART/1 memo payloads the house issued TO the player,
    as (ledger_index, raw bytes), mirroring the House's own scan."""
    out, marker = [], None
    while True:
        p = {"account": house, "ledger_index_min": -1, "ledger_index_max": -1,
             "limit": 200, "forward": False}
        if marker:
            p["marker"] = marker
        res = rpc(rpc_url, "account_tx", p)
        for item in res.get("transactions", []):
            tx = item["tx"]
            if tx.get("Destination") != player:
                continue
            for memo in tx.get("Memos", []):
                m = memo["Memo"]
                if m.get("MemoType", "").upper() == MEMO_TYPE_HEX:
                    out.append((tx["ledger_index"], bytes.fromhex(m["MemoData"])))
        marker = res.get("marker")
        if not marker:
            break
    return out


def fetch_trail(rpc_url, houses, player):
    entries = []
    for house in houses:
        entries.extend(fetch_house_entries(rpc_url, house, player))
    entries.sort(key=lambda e: e[0])
    return [raw for _, raw in entries]


def parse_plain_trail(raw_entries):
    """Returns (records, plains), or None when any entry is not a
    plaintext record (a legacy encrypted trail, or damage)."""
    records, plains = [], []
    for raw in raw_entries:
        try:
            rec = json.loads(raw.decode("utf-8"))
        except Exception:
            return None
        if not isinstance(rec, dict) or "v" not in rec or "seq" not in rec \
                or "kind" not in rec or "type" not in rec \
                or "data" not in rec or "prev" not in rec:
            return None
        records.append(rec)
        plains.append(raw)
    return records, plains


def level_for(xp):
    lvl = 1
    while 50 * ((lvl + 1) * (lvl + 2) // 2 - 1) <= xp:
        lvl += 1
    return lvl


def derive_sheet(records, plains):
    """The current-format derivation. Returns the sheet as text lines,
    exactly as the lab recompute prints them (core lines, then one
    HONOR line per credential) — or the single failure line."""
    prev = ZERO_PREV
    for i, (rec, raw) in enumerate(zip(records, plains)):
        if rec["seq"] != i or rec["prev"] != prev:
            return "CHAIN invalid at seq %d" % rec["seq"]
        prev = hashlib.sha256(raw).hexdigest()

    # Unknown-entry gate: named refusal, never a silent skip. Runs
    # before any derivation so an unknown entry cannot leak an xp or
    # stat effect into a sheet this reader puts its name to.
    for rec in records:
        if rec["kind"] not in KNOWN_KINDS:
            return "UNKNOWN kind=%s at seq %d" % (rec["kind"], rec["seq"])
        if rec["type"] not in KNOWN_TYPES:
            return "UNKNOWN type=%s at seq %d" % (rec["type"], rec["seq"])

    name = cls = ability = ""
    rolled = None
    for r in records:
        if r["type"] == "genesis":
            name, cls = r["data"]["name"], r["data"]["class"]
            ability = r["data"].get("ability", "")
            if "stats" in r["data"]:
                rolled = r["data"]["stats"]
    if rolled is not None:
        band = CLASS_BAND.get(cls)
        if band is None:
            return "ROLL invalid"
        for s in STATS:
            lo, hi = band[s]
            if not (lo <= rolled[s] <= hi):
                return "ROLL invalid"

    xp = sum(r["data"].get("xp", 0) for r in records)
    level = level_for(xp)
    if rolled is not None:
        stats = dict(rolled)
        per = CLASS_PER.get(cls, CLASS_PER["Knight"])
    else:
        stats = dict(KNIGHT_BASE)
        per = CLASS_PER["Knight"]
    for s in STATS:
        stats[s] += per[s] * (level - 1)
    honors = []
    for r in records:
        if r["type"] == "boss_kill":
            stats["STR"] += 2
            stats["VIT"] += 1
        elif r["type"] == "settlement":
            # Amendment E: one record settles a whole claim; its xp
            # already counted above, and its boss_kills count
            # contributes that many boss_kill stat bonuses.
            stats["STR"] += 2 * r["data"].get("boss_kills", 0)
            stats["VIT"] += r["data"].get("boss_kills", 0)
        elif r["type"] == "item_found":
            stats[r["data"]["stat"]] += r["data"]["amount"]
        elif r["type"] == "credential":
            # FORMAT v1.5 (G2): a credential is an HONOR — no xp, no
            # stat change; collected here for the honor lines.
            honors.append(r["data"])

    lines = ["CHAIN valid", "NAME " + name, "CLASS " + cls]
    if ability:
        lines.append("ABILITY " + ability)
    lines.append("XP %d" % xp)
    lines.append("LEVEL %d" % level)
    for s in STATS:
        lines.append("%s %d" % (s, stats[s]))
    lines.append("EVENTS %d" % len(records))
    for h in honors:
        scope = h.get("scope") or {}
        lines.append("HONOR %s | %s | issuer %s | %s/%s | proof %s" % (
            h.get("title", ""), h.get("line", ""), h.get("issuer", ""),
            scope.get("network", ""), scope.get("door", ""),
            h.get("proof", "")))
    return "\n".join(lines)


def derive_for_address(address, network, rpc_url=None, houses=None):
    net = NETWORKS[network]
    raw = fetch_trail(rpc_url or net["rpc"], houses or net["houses"], address)
    if not raw:
        return {"verdict": "none", "network": network, "address": address}
    parsed = parse_plain_trail(raw)
    if parsed is None:
        return {"verdict": "legacy-encrypted", "network": network,
                "address": address, "entries": len(raw)}
    records, plains = parsed
    text = derive_sheet(records, plains)
    return {"verdict": "derived", "network": network, "address": address,
            "records": records, "text": text}


def sheet_json(address, network):
    url = "%s/sheet?address=%s&network=%s" % (HOUSE_URL, address, network)
    req = urllib.request.Request(url, headers={
        "User-Agent": "BloodGrimoire-ConsoleReader/1.0 "
                      "(+https://bloodgrimoire.com/developers)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def lines_to_fields(text):
    """Parse this reader's text sheet into the /sheet field shape."""
    out = {"stats": {}, "honors": []}
    for line in text.splitlines():
        if line.startswith("NAME "):
            out["name"] = line[5:]
        elif line.startswith("CLASS "):
            out["class"] = line[6:]
        elif line.startswith("ABILITY "):
            out["ability"] = line[8:]
        elif line.startswith("XP "):
            out["xp"] = int(line[3:])
        elif line.startswith("LEVEL "):
            out["level"] = int(line[6:])
        elif line.startswith("EVENTS "):
            out["events"] = int(line[7:])
        elif line.startswith("HONOR "):
            out["honors"].append(line[6:])
        elif " " in line and line.split(" ", 1)[0] in STATS:
            k, v = line.split(" ", 1)
            out["stats"][k] = int(v)
    return out


def demo():
    cases = [
        ("Terramike", "rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52", "mainnet"),
        ("Ace", "r4JqdxwJreTrPkScFyahSn9uabCsV6qxMM", "testnet"),
        ("Vector", "rpPiGJQB7p6etiNBiNXRc7BnS35VxGcE4k", "testnet"),
    ]
    all_ok = True
    for label, address, network in cases:
        mine = derive_for_address(address, network)
        house = sheet_json(address, network)
        print("== %s (%s, %s)" % (label, network, address))
        if mine["verdict"] != "derived" or house.get("verdict") != "ok":
            print("  MISMATCH verdicts: reader=%s house=%s"
                  % (mine["verdict"], house.get("verdict")))
            all_ok = False
            continue
        got = lines_to_fields(mine["text"])
        want = house["sheet"]
        fields = ["name", "class", "ability", "xp", "level", "events"]
        bad = [f for f in fields if got.get(f) != want.get(f)]
        bad += ["stat:" + s for s in STATS
                if got["stats"].get(s) != want["stats"].get(s)]
        want_honors = ["%s | %s | issuer %s | %s/%s | proof %s" % (
            h["title"], h["line"], h["issuer"], h["scope"]["network"],
            h["scope"]["door"], h["proof"]) for h in want.get("honors", [])]
        if got["honors"] != want_honors:
            bad.append("honors")
        if bad:
            all_ok = False
            print("  MISMATCH fields: %s" % ", ".join(bad))
            print("  reader: %s" % json.dumps(got, sort_keys=True))
            print("  house : %s" % json.dumps(want, sort_keys=True))
        else:
            print("  AGREE field-for-field: xp=%d level=%d events=%d honors=%d"
                  % (want["xp"], want["level"], want["events"],
                     len(want.get("honors", []))))
    print("DEMO %s" % ("AGREE on all cases" if all_ok else "DISAGREE"))
    return 0 if all_ok else 1


def main():
    args = sys.argv[1:]
    if "--demo" in args:
        return demo()
    network = "mainnet"
    if "--network" in args:
        network = args[args.index("--network") + 1]
    rpc_url = None
    if "--rpc" in args:
        rpc_url = args[args.index("--rpc") + 1]
    houses = None
    if "--house" in args:
        houses = [a for i, a in enumerate(args)
                  if i > 0 and args[i - 1] == "--house"]
    positional = [a for a in args if not a.startswith("--")
                  and a not in (network, rpc_url) and a not in (houses or [])]
    if not positional:
        print(__doc__)
        return 2
    result = derive_for_address(positional[0], network, rpc_url, houses)
    if result["verdict"] == "derived":
        print(result["text"])
    elif result["verdict"] == "legacy-encrypted":
        print("LEGACY-ENCRYPTED trail: %d entries — this trail opens "
              "under its own version's path (see COMPATIBILITY.md)"
              % result["entries"])
    else:
        print("NO TRAIL: no house-issued BLOODCART/1 entries for %s on %s"
              % (positional[0], network))
    return 0


if __name__ == "__main__":
    sys.exit(main())
