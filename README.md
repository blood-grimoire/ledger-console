# Ledger Console

**The cartridge loading and rewarding system, saved as its own thing.**

A Ledger Console cartridge is a character — or any stateful thing — that
lives on the XRPL as a **trail**: a chain of small payments from a house
account to a player's wallet, each carrying one event record in its memo.
Nothing about the character is stored anywhere else. Stats are never
written down; they are **derived** from the events by published formulas,
so any loader that follows the format reads the same character, and a
tampered trail fails its own hash chain in the open.

The console is the machinery around the trail:

- **Load** — read a wallet's trail from the public ledger and rebuild
  the sheet, judged by a small Blood-compiled core, never by the page's
  arithmetic.
- **Prove** — the front door: paste a wallet address, approve a Xaman
  **SignIn** (not a transaction; it spends nothing), and the house
  issues a short-lived session only when the account that signed
  *matches* the address claimed. Claim, proof, match.
- **Create** — under a proven session, the house rolls a genesis inside
  published bands and writes the birth record to the trail.
- **Reward** — a game produces a *claim* (a seed, the character's
  config, and the run's full input log). The house **re-simulates the
  run deterministically** with the game's own core and pays only on an
  exact match — rewards land as new trail entries (an `xp_gain`, then
  one `boss_kill` per whale, in the worked example below). Refusals are
  logged with both sides of the comparison preserved.

Frozen 2026-12-26 from the live Blood Grimoire system, exactly as it
stood proven that day. See [PROVENANCE.md](PROVENANCE.md) for the exact
sources. The living system continues in
[blood-cartridge](https://github.com/blood-grimoire/blood-cartridge),
[bloodhook-defense](https://github.com/blood-grimoire/bloodhook-defense)
and SanguineOS; this repo is the snapshot, kept so the console can be
picked up and used in other ways and other areas.

The Ledger Console is **a publicly replayable character history with
house-controlled issuance**.

## The pieces

| Path | What it is |
|---|---|
| [FORMAT.md](FORMAT.md) | The governing format — BLOODCART/1 as it stands: the base format, the v1.1 creation/claim amendments, the v1.2 ceremony, the **v1.3 front door**, the A5 retire step, and the D1–D4 claim-height (prefix verification) amendment. The centerpiece; everything else implements it. |
| [core/](core/) | The reference core in Blood (`main.blood`) and its zero-import WebAssembly build (`build/cartridge.wasm`) — the sheet judge the loader embeds. It verifies the hash chain over the records and derives the sheet; no stat is computed in JavaScript. |
| [house-worker/](house-worker/) | The house endpoint (Cloudflare Worker) as deployed: doors, sessions, trail derivation, claim replay, issuance, caps, and the refusal log. `deploy.py` deploys it; `read_refusals.py` reads the refusal log; `TEST-RECEIPTS.md` is its test record. |
| [loader/](loader/) | The Cartridge Loader as a standalone page — the same code that runs as a window inside SanguineOS, extracted to run on its own against `https://house.bloodgrimoire.com`. Front door, sheet view, create, claim paste, and the legacy lab paths. Open `loader/index.html` in a browser; add `?cartnet=testnet` for the rehearsal network. |
| [tools/](tools/) | The independent verification path: `recompute.py` (with `cart.py`, its import) recomputes a sheet from the ledger alone in Python, and `claimcheck.mjs` replays a claim against the game core outside the house — a second implementation to check the first against. Added 2026-12-27 (Milestone 3): `recompute_current.py`, the reader for the current live format (settlement + credential entries), with `test_readers.py` fixtures and the version map in [COMPATIBILITY.md](COMPATIBILITY.md). The frozen `recompute.py` is preserved as-is for the pre-settlement format. |
| [TRAIL.md](TRAIL.md) | The original spike trail: six entries, two throwaway accounts, one fictional knight — where the format was first proven. |

## Architecture in one page

**Trail.** A trail is a sequence of 1-drop Payments, house → player,
each carrying one memo of type `BLOODCART/1`. Under the current door
(v1.3) the memo data is the event record itself, as canonical JSON:
`{v, seq, kind, type, data, prev}` — `prev` is the SHA-256 of the
previous record, so the trail is a hash chain anyone can audit. The
genesis record carries the character's rolled base stats and starting
ability; every later record is an event (`xp_gain`, `boss_kill`, …).
XP is the sum over events; level and stats are derived by the published
formulas in FORMAT §6/A2 — including, in the worked example, +2 STR and
+1 VIT per `boss_kill`, which is why a character grows by playing.

**Doors.** Reading is public: a sheet is plaintext on a public ledger
and needs no credential. *Control* is what the door gates. The front
door (FORMAT C1–C8) turns a Xaman SignIn into an HMAC house session
bound to one address and one network (~2 h, held by the client in page
memory only). Creation and claims require a session, and a claim's
player must equal the session's proven address. The earlier doors —
the v1.1 message signature and the v1.2 sign-only template ceremony,
both deriving a key from a wallet signature — remain in the format and
in the loader's legacy paths; characters born under them (Aldric,
Sable, Mira, Primus) still open by their own versions' keys.

**Claims and rewards.** A claim is `{player, seed, config, steps,
result}`: the run's seed, the character config it ran under, every
input step, and the result it states. The house derives the sheet from
the player's own trail, verifies the claimed config against it —
against the trail **prefix** of the height the claim declares, per
amendment D, so a sheet honestly read while a previous reward was
still landing is not refused for the house's timing — then replays
the steps through the game's deterministic core inside the Worker.
Rewards issue only when the replay matches the stated result exactly.
Issuance follows reliable-submission discipline: a queued transaction
is *pending*, watched to its fate, never re-sent blind. Caps stand at
1 creation per address per day, 10 claims per address per day, 200
issued entries per day globally.

**Refusals.** Every refusal — config gate or replay — is written to a
durable log (KV) with the claimed and derived configs, the stated and
replayed results, and a hash of the step log (never the steps, never a
session). A refusal is evidence, not silence.

## What the recompute proves — and what it does not

"Anyone can recompute the sheet" is one claim, not five. Separated:

1. **Character state is publicly recomputable — stands.** The trail
   is public plaintext on a public ledger, and the readers are
   deterministic: the Blood core in [core/](core/) and the
   independent Python recompute in
   [tools/recompute.py](tools/recompute.py) derive the same sheet
   from the same trail, and a tampered trail fails its own hash
   chain.
2. **Character history has a recognized issuer — stands.** Only the
   house account writes trail entries; every entry is a house-signed
   payment on the public ledger, so each record's issuer is the
   house account itself, checkable on the ledger.
3. **Gameplay was valid — stands only where the house's replay
   verified it.** A reward entry exists because the house
   re-simulated the claimed run deterministically and the replay
   matched the stated result exactly before anything was written.
   Entries the house writes outside a verified claim — the genesis
   record, house actions — rest on the house's own authority, not on
   replay evidence.
4. **Issuance was fair — bounded, not proven.** Issuance follows
   the published caps and reward table as enforced by the Worker
   (see FORMAT.md and the claim/reward rules above). The cap state
   is in-memory, so the enforcement is exactly as strong as stated
   in [Operating limits](#operating-limits-as-they-actually-stand)
   below — no stronger.
5. **The issuer cannot exceed its authority — NOT established.**
   The house seed is a Worker secret and the caps are the house's
   own discipline, not an externally enforced constraint: nothing
   outside the house's own code stops the house from issuing beyond
   them. (The [Honest limits](#honest-limits) section below says the
   same in other words.)

## Use it somewhere else

The console is game-shaped only in its worked example. To plug another
game — or another kind of area entirely — into it, you define three
things, and the console supplies the rest:

1. **Your event kinds and genesis.** What a genesis record carries
   (the rolled attributes and their published bands — FORMAT A2 is the
   worked example), and the event types your area appends, with the
   derivation formulas that turn events into state (FORMAT §6).
2. **Your claim shape and replay core.** A claim is a seed, a config,
   an input log, and a stated result. Your replay must be
   *deterministic*: the same core the player ran is the core the house
   replays. Major Blood's instantiation is FORMAT A3–A5 plus the
   `bloodhook-defense` core; `tools/claimcheck.mjs` shows the replay
   driver shape.
3. **Your reward table.** What a verified claim pays, expressed as
   trail entries (the worked example: `xp = 10 × waves + 2 × greens`,
   then 25 XP per whale as its own `boss_kill` entry).

The console supplies the trail format and hash chain, the doors and
sessions, the sheet derivation engine, prefix-verified config
checking, replay-gated issuance with reliable submission, caps, and
the refusal log. A new area is a FORMAT profile plus a core — the
house and loader patterns carry over as they stand.

## Operating limits, as they actually stand

The limits below are read from the house Worker's own source
(`house-worker/src/worker.js`), not from intent. Where a limit is
weaker than it sounds, this section says so.

- **The caps, and where their state lives.** 1 creation per address
  per day, 10 verified claims per address per day, 200 issued
  entries per day globally. The counts live in memory in the Worker
  isolate (`capState`, keyed by UTC day) — there is no durable store
  behind them. If the isolate restarts, the day's counts reset to
  zero and counting starts fresh. Plainly: the caps are a
  release-candidate guardrail, not a hard daily bound; across
  restarts, more than the stated numbers can issue in a day.
- **Duplicate prevention, as it actually stands.** Creation is
  ledger-checked: before a genesis is written, the house reads the
  address's trail from the ledger itself and refuses a second
  genesis to any address that already has one — that check is as
  durable as the ledger. Claims are gated by replay-before-pay: the
  house re-simulates the run and pays only on an exact match, and
  reliable submission means a transaction once submitted is watched
  to its fate and never re-signed or re-sent blind; a pending entry
  is counted against the caps so nothing races it. The trail's hash
  chain (`prev` = SHA-256 of the previous record, `seq` counting up)
  makes the history tamper-evident. What does **not** exist: a
  persistent dedupe store for claims. Nothing records that a given
  claim was already paid — the only durable store, the refusal-log
  KV, records refusals only. The identical claim submitted again
  replays to the same match and pays again, bounded only by the
  in-memory caps above.
- **Open item: the unresolved replay discrepancy.** One production
  claim — a long retire-ended run — stands refused at the replay
  stage; the court chose not to debug it, and its claimed/replayed
  pair is preserved in the refusal log (see
  [Honest limits](#honest-limits) below). It is an open item, not a
  closed one: no regression case exists for it yet.
- **Signing-key recovery and rotation, as actually practiced.** The
  house seed lives in a Cloudflare Worker secret, set through the
  Cloudflare API from its lab file; the lab copies stand in
  mode-600 files outside the source repos (see
  [PROVENANCE.md](PROVENANCE.md)). The one seed loss on record is
  the first *testnet* house seed, destroyed when a service restart
  wiped the scratch state it lived in; the recovery, as practiced,
  was to stand up a replacement house account and abandon the old
  one (recorded in
  [house-worker/TEST-RECEIPTS.md](house-worker/TEST-RECEIPTS.md)).
  No rotation has ever been performed on the mainnet house, and
  there is no threshold or judge-held custody in this beta shape —
  the court's Bloodlock work is the production shape for anything
  of value.
- **The house float.** The mainnet house account was funded
  externally by Mike's own hand: 3 XRP, funded 2026-12-26, against
  a standing recommendation of 25 XRP (Mike's sizing call). The
  float has landed; the mainnet profile issues.

> **Dated note — 2026-12-27 (the snapshot text above stands as
> frozen; this note records what changed after the freeze).** The
> House's engineering controls were rebuilt (Milestone 1,
> package B; book record `strategy/HOUSE-CONTROLS-2026-12-27.md`).
> The caps now live in a durable D1 store and survive restarts —
> check-and-increment is a single conditional statement per
> counter, values unchanged (1 / 10 / 200, UTC day). Claims and
> creations carry a fingerprint recorded in the store before
> issuance; an identical resubmission is refused as a duplicate,
> and the store's counters reconcile against the ledger trail by
> a read-back script. An emergency issuance suspension flag sits
> in the same store, flippable by an account-authenticated ops
> script without a redeploy; while set, creation and claims
> refuse and sheets still read. Signing-key recovery and
> rotation are documented (`house-worker/ROTATION.md`) and were
> rehearsed end-to-end on the testnet house, which rotated to a
> new account with its history kept readable by previous-address
> scanning; the mainnet key was not touched. The saved-claim
> replay pair named in the open item above is now preserved as a
> permanent regression fixture in the cartridge repo
> (`tests/fixtures/saved-claim-replay-2026-12-26.json`); the
> debug itself remains parked, unresolved, exactly as the
> snapshot states. What did not change: the caps remain the
> house's own discipline in the house's own store — no external
> party enforces them — and the gate is a sequence of atomic
> statements, not one transaction spanning the ledger
> submission, so a crash mid-issuance can leave a claim
> reserved-but-unissued (it fails toward not paying).

## Honest limits

- **Trails are public.** Under v1.3 the records are plaintext on a
  public ledger. The door gates *control* — who may create and claim —
  not confidentiality: anyone can read anyone's sheet. There is no
  player-held key in this design, and nothing about it should be
  mistaken for encryption.
- **The house custodies issuance.** Only the house account can write
  trail entries, and its seed lives in a Cloudflare Worker secret —
  beta shape, stated plainly. Cap state is in-memory per isolate and
  resets on restart. The production shape for anything of value is a
  judge-held custody design (the court's Bloodlock work), not this.
  Players' wallets are never custodied: a player only ever proves
  control of their own address.
- **Exactness refuses.** A claim that does not replay to the digit is
  refused, by design. One production claim — a long retire-ended run —
  stands refused at the replay stage as of the freeze; the court chose
  not to debug it, and its claimed/replayed pair is preserved in the
  refusal log.
- **Pre-alpha, pre-1.0.** Blood (the language the cores are written
  in) is pre-alpha and the format is a 0.x-era design: no backward
  compatibility is promised before 1.0, and the cryptography around
  the legacy doors is unaudited.

## Live proof, as recorded

Scoped to what the court's records in the
[Grimoire book](https://github.com/blood-grimoire/grimoire) actually
prove, no further:

- The front door was proven live on XRPL mainnet on 2026-12-26: a
  SignIn payload resolved signed in ~78 seconds, and the returned
  account matched the claimed address (strategy/CEREMONY-DOOR-RULINGS
  and FRONT-DOOR-BUILD records).
- The first real-wallet character, **Terramike** (Mage), was created
  by his owner through the door on the live site: genesis tx
  `CE6CE752…`, ledger 109258537, tesSUCCESS.
- His first claim paid in full — an `xp_gain` of 300 plus 25
  `boss_kill` entries, 925 XP, level 5 — with the chain verified from
  the trail alone by the independent recomputation.
- After the config-gate fix, a claim made from the in-game Claim XP
  button (the loader session handed to the game window) paid +254 XP:
  Terramike stands at 54 events, 1,864 XP, level 8, chain valid.
- The house endpoint is live at https://house.bloodgrimoire.com and
  the loader's home is the Cartridge Loader window of
  https://bloodgrimoire.com — this package's `loader/` is that same
  loader standing alone.

MIT. See [LICENSE](LICENSE).
