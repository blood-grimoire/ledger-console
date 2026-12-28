# Reader compatibility — which reader opens which trail

The Ledger Console froze on 2026-12-26 with the pre-settlement format.
The live House kept moving: settlement entries (Amendment E), the
agent door (FORMAT v1.4), and credential entries (v1.5). This table
is the map between format versions and readers. It was added in
Milestone 3 (2026-12-27) alongside the current-format reader; the
frozen package itself was NOT re-frozen — a re-freeze remains a
separate act on Mike's word.

## The readers

| Reader | Where | Reads |
| --- | --- | --- |
| Frozen recompute | `tools/recompute.py` (this repo, unchanged since the freeze) | Encrypted trails of the v1.0–v1.2 shape, decrypted with the trail's lab signature; entry types genesis / xp_gain / level_grant / boss_kill / item_found / checkpoint |
| Current recompute | `tools/recompute_current.py` (this repo, added 2026-12-27) | Plaintext trails of the v1.3+ shape, scanned from the House accounts' histories; every type the frozen reader knows, plus settlement (Amendment E) and credential (v1.5) |
| House deriveSheet | `house-worker/` (frozen copy) and the live House | The same derivation as the current recompute; the live House is the issuance authority, this console is the independent check on it |
| Lab recompute | the cartridge repo's `tools/recompute.py` | The development original of the current derivation, honors included |

## Format versions × support

| FORMAT | Trail shape | Frozen reader | Current reader |
| --- | --- | --- | --- |
| v1.0 / v1.1 | Encrypted entries on the player's history; per-kill reward entries | **Full** — its native shape | No — reports the trail as legacy-encrypted, by name |
| v1.2 (ceremony) | Encrypted entries; ceremony genesis | **Full** — same envelope | No — legacy-encrypted, by name |
| v1.3 (front door) | Plaintext entries, house-issued; legacy reward entries (xp_gain + boss_kill per claim) | No — it would try to decrypt plaintext | **Full** |
| v1.3 + Amendment E | Plaintext; ONE settlement entry per claim (xp + boss_kills carried in the record) | No | **Full** — settlement xp counts once; boss_kills contribute the stat bonuses |
| v1.4 (agent door) | Same trail shapes as v1.3+E; the door differs, the trail does not | No | **Full** |
| v1.5 (credential) | Adds credential entries (kind `game`, type `credential`) | No | **Full** — a credential is an honor: surfaced as an HONOR line, never xp, never a stat |

## Unknown entries — the named semantics

A record whose `kind` is not `game`, or whose `type` is not in the
current reader's known set, **refuses the whole trail**:

```
UNKNOWN type=<t> at seq <n>
UNKNOWN kind=<k> at seq <n>
```

The reader never skips an entry it does not understand: a skipped
entry could carry xp or stat effects, and a sheet derived past it
would be a misread presented as a reading. Refusal is the handling.

One deliberate divergence, stated plainly: the House's deriveSheet
currently passes an unknown type through, counting only its `data.xp`
into the total. On every trail that exists today the House and this
reader agree field for field — no unknown type has ever been issued.
If a future FORMAT version adds a type, this reader refuses until it
is taught the type; the House's behavior under the same entry is the
format's open question, recorded here rather than settled here.

## Fixtures and the live demonstration

`tools/test_readers.py` carries a representative fixture per version
above (v1.1 shape, v1.3 legacy rewards, Amendment E settlement, v1.5
credential), the two unknown-entry refusals, a tamper case, and a
cross-reader agreement check on the types both readers know:
**8/8 PASS** (2026-12-27).

`tools/recompute_current.py --demo` derives three live trails from
the public ledger and compares each against the House's `/sheet`
answer field for field — Terramike (mainnet), Ace and Vector
(testnet): **AGREE on all cases** (2026-12-27; Ace's trail includes
the first credential ever issued, reproduced here as an honor).
The same reader's text output is byte-identical to the lab
recompute's on all three trails.
