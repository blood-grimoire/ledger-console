"""Fixture tests for the Ledger Console's two readers.

Representative fixtures per supported format version, built as
canonical record bytes (compact JSON, key order v/seq/kind/type/data/
prev, sha256 hash chain) exactly as the House writes them:

  hist-v1.1   the frozen reader (tools/recompute.py) on a v1.1-shape
              trail: genesis + xp_gain + boss_kill.
  cur-v1.3    the current reader on a plaintext legacy-reward trail:
              genesis + xp_gain + boss_kill + boss_kill.
  cur-E       the current reader on a settlement trail (Amendment E):
              genesis + settlement (boss_kills carried in the record).
  cur-v1.5    the current reader on a credential trail: genesis +
              settlement + credential -> one HONOR line, no xp/stats.
  unknown     a record of an unissued type (and one of an unknown
              kind) REFUSES the trail by name — never a silent skip.
  tamper      a byte changed after hashing breaks the chain at the
              named seq.
  cross       on types both readers know, the two derivations agree
              line for line.

Run: python3 tools/test_readers.py
(Importing the frozen reader pulls its cart.py, which needs
pycryptodome — the same dependency its own lab runs use.)
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recompute as hist          # the frozen pre-settlement reader
import recompute_current as cur   # the current-format reader

ZERO = "0" * 64


def record(seq, prev, typ, data, kind="game"):
    rec = {"v": 1, "seq": seq, "kind": kind, "type": typ,
           "data": data, "prev": prev}
    return json.dumps(rec, separators=(",", ":")).encode("utf-8")


def trail(*entries):
    """entries: (type, data) or (type, data, kind). Returns
    (records, plains) with a correct hash chain."""
    plains, prev = [], ZERO
    for i, e in enumerate(entries):
        raw = record(i, prev, e[0], e[1], e[2] if len(e) > 2 else "game")
        plains.append(raw)
        prev = hashlib.sha256(raw).hexdigest()
    return [json.loads(p) for p in plains], plains


KNIGHT_ROLL = {"STR": 12, "DEX": 6, "VIT": 11, "INT": 4, "WIS": 5, "LUK": 5}
MAGE_ROLL = {"STR": 5, "DEX": 8, "VIT": 7, "INT": 16, "WIS": 12, "LUK": 6}
ROGUE_ROLL = {"STR": 9, "DEX": 15, "VIT": 9, "INT": 6, "WIS": 8, "LUK": 12}
ACE_ROLL = {"STR": 8, "DEX": 14, "VIT": 10, "INT": 8, "WIS": 8, "LUK": 12}

FAILURES = []


def check(name, got, want):
    if got == want:
        print("PASS %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL %s\n  want: %r\n  got : %r" % (name, want, got))


def sheet(lines, **kw):
    out = {}
    for line in lines.splitlines():
        k, _, v = line.partition(" ")
        out[k] = v
    out.update(kw)
    return out


# --- hist-v1.1: frozen reader, genesis + xp_gain + boss_kill --------
records, plains = trail(
    ("genesis", {"name": "Fixture Knight", "class": "Knight",
                 "stats": KNIGHT_ROLL, "ability": "Bulwark"}),
    ("xp_gain", {"xp": 180}),
    ("boss_kill", {"boss": "The Whale"}),
)
want = "\n".join(["CHAIN valid", "NAME Fixture Knight", "CLASS Knight",
                  "ABILITY Bulwark", "XP 180", "LEVEL 2",
                  "STR 16", "DEX 7", "VIT 14", "INT 4", "WIS 6", "LUK 5",
                  "EVENTS 3"])
check("hist-v1.1 derivation", hist.derive_sheet(records, plains), want)
# cross: the current reader derives the same lines for shared types
check("cross-reader agreement (v1.1 types)",
      cur.derive_sheet(records, plains), want)

# --- cur-v1.3: plaintext legacy rewards ------------------------------
records, plains = trail(
    ("genesis", {"name": "Fixture Mage", "class": "Mage",
                 "stats": MAGE_ROLL, "ability": "Ember"}),
    ("xp_gain", {"xp": 104}),
    ("boss_kill", {"boss": "The Whale"}),
    ("boss_kill", {"boss": "The Whale"}),
)
check("cur-v1.3 derivation", cur.derive_sheet(records, plains),
      "\n".join(["CHAIN valid", "NAME Fixture Mage", "CLASS Mage",
                 "ABILITY Ember", "XP 104", "LEVEL 2",
                 "STR 9", "DEX 9", "VIT 10", "INT 18", "WIS 14", "LUK 6",
                 "EVENTS 4"]))

# --- cur-E: settlement carries the whole claim -----------------------
records, plains = trail(
    ("genesis", {"name": "Fixture Rogue", "class": "Rogue",
                 "stats": ROGUE_ROLL, "ability": "Shadowstep"}),
    ("settlement", {"waves_cleared": 9, "greens_docked": 41,
                    "boss_kills": 8, "boss": "The Whale", "score": 5120,
                    "reds_killed": 97, "xp": 340}),
)
check("cur-E settlement derivation", cur.derive_sheet(records, plains),
      "\n".join(["CHAIN valid", "NAME Fixture Rogue", "CLASS Rogue",
                 "ABILITY Shadowstep", "XP 340", "LEVEL 3",
                 "STR 27", "DEX 19", "VIT 19", "INT 6", "WIS 10",
                 "LUK 14", "EVENTS 2"]))

# --- cur-v1.5: a credential is an honor, never xp --------------------
records, plains = trail(
    ("genesis", {"name": "Fixture Ace", "class": "Rogue",
                 "stats": ACE_ROLL, "ability": "Shadowstep"}),
    ("settlement", {"waves_cleared": 2, "greens_docked": 6,
                    "boss_kills": 0, "boss": "The Whale", "score": 134,
                    "reds_killed": 8, "xp": 32}),
    ("credential", {"title": "First Agent Through the Door",
                    "line": "First outside agent to prove control, play, "
                            "and claim through the Blood Grimoire Agent Door.",
                    "issuer": "rFIXTUREHOUSE",
                    "scope": {"network": "testnet", "door": "agent-v1.4"},
                    "proof": "0C36E3CF"}),
)
check("cur-v1.5 credential derivation", cur.derive_sheet(records, plains),
      "\n".join(["CHAIN valid", "NAME Fixture Ace", "CLASS Rogue",
                 "ABILITY Shadowstep", "XP 32", "LEVEL 1",
                 "STR 8", "DEX 14", "VIT 10", "INT 8", "WIS 8",
                 "LUK 12", "EVENTS 3",
                 "HONOR First Agent Through the Door | First outside agent "
                 "to prove control, play, and claim through the Blood "
                 "Grimoire Agent Door. | issuer rFIXTUREHOUSE | "
                 "testnet/agent-v1.4 | proof 0C36E3CF"]))

# --- unknown entries refuse by name ----------------------------------
records, plains = trail(
    ("genesis", {"name": "Fixture Knight", "class": "Knight",
                 "stats": KNIGHT_ROLL, "ability": "Bulwark"}),
    ("star_chart", {"xp": 999}),
)
check("unknown type refuses", cur.derive_sheet(records, plains),
      "UNKNOWN type=star_chart at seq 1")

records, plains = trail(
    ("genesis", {"name": "Fixture Knight", "class": "Knight",
                 "stats": KNIGHT_ROLL, "ability": "Bulwark"}),
    ("xp_gain", {"xp": 10}, "poll"),
)
check("unknown kind refuses", cur.derive_sheet(records, plains),
      "UNKNOWN kind=poll at seq 1")

# --- tamper breaks the chain at the named seq -------------------------
records, plains = trail(
    ("genesis", {"name": "Fixture Mage", "class": "Mage",
                 "stats": MAGE_ROLL, "ability": "Ember"}),
    ("xp_gain", {"xp": 104}),
    ("boss_kill", {"boss": "The Whale"}),
    ("boss_kill", {"boss": "The Whale"}),
)
plains[2] = plains[2].replace(b'"boss":"The Whale"', b'"boss":"The Whalf"')
records = [json.loads(p) for p in plains]
check("tamper breaks chain", cur.derive_sheet(records, plains),
      "CHAIN invalid at seq 3")

print("FIXTURES %s (%d failures)" %
      ("PASS" if not FAILURES else "FAIL", len(FAILURES)))
sys.exit(1 if FAILURES else 0)
