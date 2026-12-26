"""Independent recomputation of the character sheet, from the ledger alone.

Fetches the player account's transactions from a public testnet node,
keeps the BLOODCART/1 entries, decrypts them with the key derived from the
lab signature, verifies the hash chain, and derives the sheet by FORMAT.md
section 6 as amended by version 1.1 (appendix A1/A2). This is a second
implementation of the spec, written against the JSON data model; the
Blood core parses the canonical text itself.

The derivation lives in derive_sheet(records, plains) so the house runner
(house.py) derives by the same published rules.

Outputs:
  - the sheet as text lines on stdout (the same lines the core prints)
  - the decrypted canonical records, one per line, to the file named by
    argv[1] (default: lab/records.txt) for the Blood core to consume

Usage: recompute.py [records_out] [--tamper] [--lab PATH]
  --tamper flips one character in the third record's data before the chain
  check, to prove the chain fails at the right seq.
  --lab PATH reads a different lab file (address + signature) than the
  default Aldric lab file.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from cart import MEMO_TYPE_HEX, ZERO_PREV, decrypt, derive_key, load_lab  # noqa: E402

import urllib.request  # noqa: E402

RPC = "https://s.altnet.rippletest.net:51234"
STATS = ["STR", "DEX", "VIT", "INT", "WIS", "LUK"]
KNIGHT_BASE = {"STR": 10, "DEX": 6, "VIT": 9, "INT": 4, "WIS": 5, "LUK": 5}
KNIGHT_PER = {"STR": 2, "DEX": 1, "VIT": 2, "INT": 0, "WIS": 1, "LUK": 0}
CLASS_PER = {
    "Knight": KNIGHT_PER,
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


def rpc(method, params):
    body = json.dumps({"method": method, "params": [params]}).encode("utf-8")
    req = urllib.request.Request(RPC, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["result"]


def fetch_entries(account):
    out, marker = [], None
    while True:
        p = {"account": account, "ledger_index_min": -1, "ledger_index_max": -1,
             "limit": 100, "forward": False}
        if marker:
            p["marker"] = marker
        res = rpc("account_tx", p)
        for item in res.get("transactions", []):
            tx = item["tx"]
            for memo in tx.get("Memos", []):
                m = memo["Memo"]
                if m.get("MemoType", "").upper() == MEMO_TYPE_HEX:
                    out.append((tx["ledger_index"], bytes.fromhex(m["MemoData"])))
        marker = res.get("marker")
        if not marker:
            break
    out.sort(key=lambda e: e[0])
    return [env for _, env in out]


def fetch_records(account, key):
    """Decrypt the account's whole trail. Returns (records, plains)."""
    envelopes = fetch_entries(account)
    plains = [decrypt(key, e) for e in envelopes]
    records = [json.loads(p) for p in plains]
    return records, plains


def level_for(xp):
    lvl = 1
    while 50 * ((lvl + 1) * (lvl + 2) // 2 - 1) <= xp:
        lvl += 1
    return lvl


def derive_sheet(records, plains):
    """The published derivation. Returns the sheet as text lines, exactly
    as the Blood core prints them (or the single failure line)."""
    prev = ZERO_PREV
    for i, (rec, raw) in enumerate(zip(records, plains)):
        if rec["seq"] != i or rec["prev"] != prev:
            return "CHAIN invalid at seq %d" % rec["seq"]
        prev = hashlib.sha256(raw).hexdigest()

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
        per = CLASS_PER.get(cls, KNIGHT_PER)
    else:
        stats = dict(KNIGHT_BASE)
        per = KNIGHT_PER
    for s in STATS:
        stats[s] += per[s] * (level - 1)
    for r in records:
        if r["type"] == "boss_kill":
            stats["STR"] += 2
            stats["VIT"] += 1
        elif r["type"] == "item_found":
            stats[r["data"]["stat"]] += r["data"]["amount"]

    lines = ["CHAIN valid", "NAME " + name, "CLASS " + cls]
    if ability:
        lines.append("ABILITY " + ability)
    lines.append("XP %d" % xp)
    lines.append("LEVEL %d" % level)
    for s in STATS:
        lines.append("%s %d" % (s, stats[s]))
    lines.append("EVENTS %d" % len(records))
    return "\n".join(lines)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tamper = "--tamper" in sys.argv
    lab_path = None
    if "--lab" in sys.argv:
        lab_path = sys.argv[sys.argv.index("--lab") + 1]
        args = [a for a in args if a != lab_path]
    out_path = args[0] if args else os.path.expanduser(
        "~/workspace/blood-deep-dive/cartridge-lab/records.txt")
    lab = load_lab(lab_path) if lab_path else load_lab()
    key = derive_key(lab["player_signature_hex"])
    records, plains = fetch_records(lab["player_address"], key)
    if tamper:
        third = plains[2].decode("utf-8")
        plains[2] = third.replace('"xp":180', '"xp":181').encode("utf-8")
        records = [json.loads(p) for p in plains]

    with open(out_path, "w") as f:
        for raw in plains:
            f.write(raw.decode("utf-8") + "\n")

    print(derive_sheet(records, plains))


if __name__ == "__main__":
    main()
