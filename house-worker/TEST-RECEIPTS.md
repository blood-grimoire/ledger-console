# Blood Cartridge House Endpoint — Test Receipts

Built and tested 2026-12-26. Worker name: **bloodcart-house**.

- workers.dev test route: https://bloodcart-house.terramike.workers.dev
- Routed (go-live mandate, Mike 2026-12-26 09:43 PT): https://house.bloodgrimoire.com
- Configurations, labeled as ruled:
  - **mainnet = primary (built, read-only checked, nothing spent)**
  - **testnet = rehearsal (all issuance tests ran here)**

No seed, player signature, or cartridge key appears in this file.

## Configuration state

| Profile | Node | House account | Seed |
|---|---|---|---|
| mainnet (primary, active default) | https://s1.ripple.com:51234 | r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx | Worker secret HOUSE_SEED_MAINNET (verified locally to derive exactly this address; value never printed) |
| testnet (rehearsal) | https://s.altnet.rippletest.net:51234 | rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB | Worker secret HOUSE_SEED_TESTNET |

A request selects its profile with an optional `"network"` field; the
deployment default (NETWORK binding) is **mainnet** after the go-live
flip. Caps (in-memory per isolate, UTC day — beta shape):

- create: **1 per address per day**
- claim: **10 verified claims per address per day**
- global issuance: **200 entries per day** (genesis + reward entries)

## Testnet rehearsal — deployed endpoint (workers.dev)

Player (fresh, faucet-funded by the lab tooling): rN12piag66USLdARaGhMUDdromDHE27ecQ

### (1) POST /create — genesis issued

Request: `{"name":"Wren","class":"Knight","address":"rN12piag66USLdARaGhMUDdromDHE27ecQ","network":"testnet","signature_hex":<not recorded>,"public_key":<public value>}`

Response (200):

```json
{"verdict":"created","network":"testnet",
 "tx_hash":"CDA309AC627A77AB9E13849F4FA8EB7E2F89EBC76D4908F9615F6BB03CD7436D",
 "ledger_index":815041,"address":"rN12piag66USLdARaGhMUDdromDHE27ecQ",
 "name":"Wren","class":"Knight","ability":"Bulwark",
 "stats":{"STR":12,"DEX":6,"VIT":12,"INT":3,"WIS":9,"LUK":4},
 "verification_basis":"message-signature"}
```

Loader-side derivation check (repo tooling, `tools/recompute.py` against
the ledger alone): **CHAIN valid** — NAME Wren, CLASS Knight, ABILITY
Bulwark, XP 0, LEVEL 1, STR 12 / DEX 6 / VIT 12 / INT 3 / WIS 9 / LUK 4,
EVENTS 1. Every rolled stat sits inside the published Knight bands
(STR 12–17, DEX 5–9, VIT 11–16, INT 3–6, WIS 5–9, LUK 4–8) and matches
the Worker's roll exactly.

### (2) POST /claim — genuine run, reward issued

Claim: seed/steps replayed from the lab's recorded genuine run
(claim-page1 steps), config = the sheet derived from the player's own
trail. True result computed independently by `tools/claimcheck.mjs`:
`{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0}`.

Response (200):

```json
{"verdict":"issued","network":"testnet",
 "address":"rN12piag66USLdARaGhMUDdromDHE27ecQ",
 "replayed_result":{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0},
 "issued":[{"type":"xp_gain","xp":20,
   "tx_hash":"0253EEC2FCBA1504A6E8F877D60CEB5DE03C459D53FC1E114B3387B75F1C2025",
   "ledger_index":815063}],
 "verification_basis":"message-signature",
 "xp_before":0,"level_before":1,"xp_after":20,"level_after":1}
```

Reward math per FORMAT A5: xp = 10 × waves_cleared (2) + 2 × greens_docked (0) = 20.
Post-claim ledger check (recompute.py): CHAIN valid, XP 20, EVENTS 2.

### (3) POST /claim — altered result, refused, nothing issued

Same claim with `score` altered 23 → 24. Response (200):

```json
{"verdict":"refused","reason":"replay mismatch",
 "claimed":{"score":24,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0},
 "replayed":{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0}}
```

No entry was issued for the refused claim (the trail still ends at the
xp_gain of test 2; recompute shows EVENTS 2).

## Testnet rehearsal — pre-deploy local runs (same Worker code, Node harness)

- /create, message-signature: player rpn9Z4X2YyDQTzdUzFNARy8uqq6miUFpDe,
  genesis tx `3D92DFF697545EEB4A30C5A82B035A17E3EC1B28542C1C0E52C1BADBB4FEDB10`
  (ledger 815008); recompute CHAIN valid, stats in Knight bands.
- /claim genuine for that player: issued xp_gain 20,
  tx `6CD47E5AAA5797C4F51D6885D6C6F2AB387427D130BDB696DE9481BDED5AACE3`.
- /claim altered (score 95 → 96): refused, "replay mismatch",
  claimed 96 vs replayed 95.
- /create, **template-tx (A′) credential**: player
  rfaJohf1p66RB2jShupugs55QeVr5NQ5yE (Rogue "Sable"), genesis tx
  `053D52C691CCBB35179E8E6B9FC8839042797698D94AA21B2EDFA67A26C2A4FB`
  (ledger 815022), basis "template-tx". Loader-side check with the key
  derived as SHA-256 of the template's TxnSignature: CHAIN valid, stats
  in Rogue bands (STR 13, DEX 17, VIT 8, INT 8, WIS 8, LUK 13).

## mainnet configuration checks (read-only, nothing spent)

Via `GET /checks/mainnet` on the routed endpoint
(https://house.bloodgrimoire.com/checks/mainnet), 2026-12-26:

```json
{"profile":"mainnet","label":"mainnet = primary",
 "rpc":"https://s1.ripple.com:51234",
 "checks":{
  "server_info":{"result":"ok","validated_ledger_seq":109255786,"network_id":0},
  "house_account_info":{"result":"lookup returned actNotFound","address_configured":true},
  "issuance":"mainnet issuance is live-shaped: the house seed is configured as a Worker secret; issuance lands once the external 25 XRP float funds the house account"}}
```

- Profile loads; node connectivity and network parameters verified
  (network_id 0, validated ledger 109255786 at check time).
- House account r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx: **actNotFound —
  unfunded**, as expected. Funding is external and not this build's:
  awaiting float — one payment of 25 XRP to
  r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx from Mike's own wallet.
- Issuance path exercised read-only: `POST /create` with
  `{"network":"mainnet", ...}` for the unfunded house address as player
  returned `{"verdict":"refused","reason":"account not found on mainnet"}` —
  the path stops at the read-only account lookup; nothing was signed
  or submitted on mainnet.
- The mainnet seed → address derivation was verified locally (seed
  derives exactly r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx), so the first
  issuance after funding needs no further key work.

**Standing next step (first mainnet issuance, only once funded):** the
court's own test character first — a genesis for a court lab mainnet
player via the ceremony (template-tx) path, verified on the ledger,
hashes recorded — before any public claim of live. Note: a fresh
mainnet player needs its 1 XRP base reserve before a 1-drop genesis
can land; the house activating the court's lab player from the float
is the intended shape.

## Routed endpoint verification

- `GET https://house.bloodgrimoire.com/` → 200, service JSON, active
  profile "mainnet". (Cloudflare Worker custom domain on the
  bloodgrimoire.com zone; the main site Worker is untouched —
  https://bloodgrimoire.com/ still returns 200.)
- `GET https://bloodcart-house.terramike.workers.dev/` → same Worker.

## Walls and deviations (plainly)

1. **Cloudflare forbids compiling WebAssembly from bytes at runtime**
   ("Wasm code generation disallowed by embedder"). The first deployed
   claim attempts failed on exactly this. Fix: the game core is
   uploaded as a bundle module (game.wasm) and imported; deploy.py
   swaps the local base64 gamewasm.js for a shim that re-exports it.
   In-Worker re-simulation then ran for real — no replay was faked.
2. **A service restart wiped /tmp mid-build**, destroying the first
   testnet house seed (account rNE2KX1FPbFqHNzoJzAT4AAT3rPRQCRdQ9,
   faucet funds only, abandoned). Replaced by
   rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB; scratch state moved out of /tmp.
3. **A scratch signing test polluted player rc1's trail** (a test memo
   payment sent to the player address), so rc1 was retired and clean
   players (rc2/rc3/rc4) were used for the recorded tests.
4. **xrplcluster.com rate-limits Cloudflare egress** ("usage
   exceeded"); the mainnet profile uses s1.ripple.com:51234 instead.
5. **Codec bugs found and fixed during the build** (all caught by
   cross-checking against xrpl-py and live testnet submission):
   XRPL field-header type codes (UInt16=1, UInt32=2) and full-code
   second header byte; Ed25519 transaction signatures cover the raw
   signing data, not its hash; one wrong RIPEMD-160 word-order row
   (caught by diffing against a reference implementation).
6. **Never-sent accounts have no SigningPubKey on the ledger.**
   /create therefore also accepts a `public_key` field for the
   message-signature shape — never trusted on its own: the address is
   re-derived from it and the signature must verify. The template-tx
   credential needs no fallback (the blob carries its SigningPubKey).
7. **Beta shape, stated:** house seeds live in Worker secrets and cap
   state is in-memory per isolate (resets on restart). The Bloodlock
   judge is the production shape for anything of value.
8. FORMAT.md v1.2 (the A′ build) landed in the repo during this build
   (commit 481f6d6). Its Section B2 template is field-for-field the
   template in the build brief, and the deployed verification matches
   it (including "no other field is present"). Section B4's
   `ceremony_key` creation shape was added for parity after the v1.2
   text landed — see the additional test below.

## Front door rehearsal — FORMAT v1.3 SignIn enrollment (2026-12-26)

Built under Mike's green light of 2026-12-26 12:12 PT. The rollback
copy of the pre-front-door deployed source stands in
`rollbacks/2026-12-26-pre-frontdoor/`. New Worker secrets set through
the API (names and lengths only, never values): XAMAN_API_KEY,
XAMAN_API_SECRET (from the lab xaman-app.json), SESSION_SECRET
(HMAC key for house sessions; a copy stands in a mode-600 lab file).

**Egress verdict: DIRECT.** The Worker creates Xaman payloads from
Cloudflare egress with the declared User-Agent
`BloodGrimoire-House/0.1 (+https://bloodgrimoire.com)` — xumm.app
accepted the first creation. The hermes-hq relay was NOT needed and
was not built; `xamanCall` in worker.js carries the relay branch
(env XAMAN_RELAY_URL / XAMAN_RELAY_SECRET) dormant, for the day the
direct route is refused.

### (1) POST /signin/start — payload created from the Worker

Request: `{"address":"rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV","network":"testnet"}`
(the lab terramike testnet wallet). Response: verdict "started",
uuid `d950992b-a973-4a79-905c-cb3164243977`, sign_url and qr_png on
xumm.app, expires_in_min 5. GET /signin/status for it answered
`{"status":"pending"}` — the polling path works.

### (2) The match, both directions (mainnet, historical payload)

The door test's real signed SignIn payload
`4e43a1f1-f22c-490d-b883-1a8deaa413a7` (signed 2026-12-26 12:04 PT by
rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52) was polled through the deployed
endpoint:

- Claimed address = the signer: `{"status":"signed", ...,
  "exists":false, "signin_txid":"5FFEDC82...8E393"}` plus a house
  session (298 chars). The txid matches the door test record.
- Claimed address = a different wallet (rJz7ooSy...):
  `{"status":"refused", "reason":"the sign-in proved a different
  account than the address claimed", "signed_account":"rfYZ17..."}`.

No character was created on mainnet in this rehearsal.

### (3) POST /create — testnet genesis through a session

A rehearsal session was minted in the lab (HMAC over the lab-held
session secret; the production path takes its session from (2)).
Player rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV, name "Doorprobe",
class Mage, network testnet. The first POST's connection dropped
after the Worker acted; a ledger check (not a blind retry) proved
the genesis had landed:

- Genesis tx `BB9F5A746D94F3539E432AF1E7A9A6CA2354A611A3020CB9345BB16995342143`,
  ledger 817940 (testnet), house rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB.
- GET /sheet derives: Doorprobe, Mage, Ember, XP 0, LEVEL 1,
  STR 5 / DEX 9 / VIT 6 / INT 14 / WIS 11 / LUK 5 — every value
  inside the published Mage bands. EVENTS 1.
- The enrollment memo reads back exactly as FORMAT C4 shapes it
  (door "signin-v1.3", signin_uuid "rehearsal-2026-12-26", house,
  network). Doorprobe is a rehearsal character on testnet; it is
  not a player's character and claims no first.

### (4) POST /claim — session ownership, both directions

- Zero-reward claim (seed 42, no steps, the derived config):
  `{"verdict":"verified-no-rewards", "verification_basis":
  "signin-session", ...}` — the in-Worker replay ran, nothing
  issued, XP 0 before and after.
- Same claim with `player` set to a different address:
  `{"verdict":"refused", "reason":"the claim's player is not the
  session's proven address"}`.

### (5) GET /sheet verdicts

- Primus (mainnet, ceremony-v1): "legacy-encrypted", 1 entry.
- Wren (testnet, message-v1): "legacy-encrypted", 2 entries.
- A characterless testnet address: "none".

### (6) A wall found and fixed during the rehearsal

The first match-positive poll timed out: the status handler scanned
the PLAYER's account history for the existence check, and a busy
mainnet wallet pages for minutes. Fix: house-side scans
(`fetchHouseTrail`) — genesis is always a house-issued Payment, so
the house's own history answers existence exactly, and a v1.3 trail
is entirely house-issued. Player-side scans remain only where a
legacy trail must be opened with its key (unchanged legacy paths)
and as the /sheet fallback for the legacy verdict.

Mainnet float check after the rehearsal: house balance 1,999,909
drops — untouched. No mainnet issuance of any kind ran.

## Additional test — ceremony_key creation shape (FORMAT B4)

After the v1.2 amendment landed, /create was extended with the B4
shape (`derivation: "ceremony-tx-v1"` + `ceremony_key`) and retested
through the routed endpoint (testnet profile selected per-request):
player rBNJPLSZTsh7KQp1MVZCQZnJdU66cBZrXR (Mage "Mira"), genesis tx
`D52E5A1AF5E32A6B2DFCF27574A4DF75DF522CB39AE297B2557C566D2A3B5DC7`
(ledger 815122), basis "ceremony-key". Loader-side check with the raw
ceremony key: CHAIN valid, stats in Mage bands (STR 5, DEX 11, VIT 9,
INT 18, WIS 14, LUK 7). The key itself is not recorded here.

## terQUEUED pending fix — Reliable Transaction Submission (2026-12-26)

Filed after Mike's tap-through: Terramike's genesis (mainnet tx
`CE6CE75241996C898639C014C52DF680A33524F2D8C101AA95B95AA51E78F8EF`,
ledger 109258537, tesSUCCESS, validated 2026-12-26 12:50:11 PM PT)
was first reported by the loader as "The house refused: submit
failed: terQUEUED." The submission had not failed — the node
queued it (terQUEUED), the old submit path threw on any engine
result not starting with "tes", and the transaction validated on
its own shortly after. The character was never in danger; the
message was wrong.

The fix (src/worker.js):

- New shared helper `submitAndWait(profile, signed,
  lastLedgerSequence)`, used by both issuance paths
  (`issueEntry`, legacy envelope; `issueEntryPlain`, v1.3
  plaintext):
  - `tes*` or `ter*` at submit → the transaction stands; poll
    it by hash (1s cadence, up to 60 rounds) until it
    validates. Validated tesSUCCESS → landed. Validated with
    any other result → final failure. LastLedgerSequence
    passing unvalidated → final failure ("tx expired
    unvalidated — nothing was written"). Still inside its
    window when the in-request watch ends →
    `{pending: true, tx_hash}`. An unknown outcome never
    triggers a replacement submission: the signed transaction
    is neither re-signed nor re-sent.
  - Any other engine result at submit (tel/tem/tef/tec) →
    rejected outright, thrown as before.
- /create (both doors): a pending genesis returns
  `{verdict: "pending", tx_hash, note}` — the note states the
  transaction is queued, has not been refused, and must not be
  submitted again. The create is counted against the caps when
  the verdict is pending, so nothing can race the outstanding
  submission.
- /claim (both doors): entries issue in order; a pending entry
  stops the loop (later entries must not be submitted over the
  sequence the queued entry holds) and the response verdict is
  "pending", the issued list showing which entry is queued;
  xp_after/level_after are null until the sheet catches up.
- Loader (sanguineos artifact, edited through the artifact
  tools only): the create and claim handlers gained a pending
  branch — queued-not-refused copy, a do-not-submit-again
  warning, and 3s × 40 sheet polling that loads/reloads the
  sheet when the record lands. Rollback of the previous
  desktop: `bloodgrimoire-site/rollbacks/desktop-pre-terqueued-fix-2026-12-26.html`
  (762,057 B, SHA-256 3d48d2ed…f64a). New live desktop:
  764,940 B, SHA-256
  511a63462d0b66a6e17e54b6317d7d411a06a437aa9b40199ba93ed3d0bb9600;
  apex and www verified byte-identical to the export from a
  clean egress (hermes-hq); /play unchanged (92,193 B,
  9a1fd9fe…5edc). One mid-propagation fetch counted the old
  size while its hash already read the new bytes; three
  consecutive fetches and a cache-busted fetch then read
  764,940 B / 511a6346… consistently.

Local verification before deploy:

- node --check on the edited worker.js and xrpl.js (parsed as
  ESM): OK.
- A stubbed-RPC harness ran the extracted submitAndWait
  through six scenarios, all as designed: terQUEUED→validates
  returns the landing; tesSUCCESS→validates returns at once;
  tef at submit throws immediately (one RPC call, no poll);
  terQUEUED→LastLedgerSequence passing throws the expired
  failure; terQUEUED still inside its window at the watch's
  end returns {pending: true}; validated tec throws the final
  result.

Deploy + live probes (read-only; no ledger submission ran, no
character was created):

- Rollback of the pre-fix deployed source:
  `rollbacks/2026-12-26-pre-terqueued-fix/` (repo HEAD 1f76e93
  source — the front-door build).
- `deploy.py --write --network mainnet --route`: worker
  upload success, NETWORK = mainnet, house.bloodgrimoire.com
  domain attached.
- `GET /sheet?address=rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52`
  (mainnet) → verdict "ok": Terramike, Mage, Ember, LEVEL 1,
  XP 0, STR 7 / DEX 9 / VIT 7 / INT 18 / WIS 14 / LUK 8,
  EVENTS 1; the enrollment block reads back with signin_uuid
  9cf41fd5-4710-44ec-9938-69f90f769049 and signin_txid
  322003AFEF0358272E176FFE8FB8822FDA3B8F3EF94428841D0B239E19CDF0AD,
  exactly as issued.
- `POST /signin/start` for the lab mainnet player
  rnUH12gyKQR9UUrKLVY9h8bTdpAaB3iG2n → verdict "started",
  payload ce8bfe10-59fc-435d-abc9-020453432590 (Xaman egress
  and credentials healthy after the deploy; the payload was
  left to expire unsigned — nothing signed, nothing
  submitted).
- `GET /` → service bloodcart-house, active profile mainnet.

---

## Major Blood session-claim build — 2026-12-26

The house change is minimal: the claim replay learns the FORMAT
A5 retire step `"r"` (one line in `replay()`), and the game core
bound at deploy time gains the `bh_retire` verb. Rollback of the
pre-change source: `rollbacks/2026-12-26-pre-sessionclaim/`.
`deploy.py --write --network mainnet --route`: worker upload
success, NETWORK = mainnet, house.bloodgrimoire.com attached.

Read-only probes after the deploy (no mainnet writes of any kind):

- `GET /sheet` (mainnet) for Terramike
  rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52 → verdict "ok": 925 XP,
  LEVEL 5, EVENTS 27 — the mainnet trail exactly as its owner
  left it.
- `GET /sheet` (testnet) for Doorprobe
  rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV → verdict "ok": XP 0,
  LEVEL 1, EVENTS 1 (the rehearsal baseline).

### Live rehearsal — the full loop on testnet

The desktop loader's half stands in shipped code (the loader
publishes `window.__sosHouseSession` on sign-in success and
clears it on lock and on window close). The game half was driven
end to end in a DOM harness running the REAL embed host and the
REAL new core, with Doorprobe's sheet and a lab-minted session
(the established rehearsal pattern; the token was minted
in-process from the lab-held secret and never printed):

- The session sheet applied (Doorprobe, Mage, Ember, lvl 1); the
  retire bar stood during play.
- Passive play to 2 docked greens, then **Retire** at wave 1:
  the claim log ran 912 steps and ends in `"r"`; the claim's
  result read {score 10, waves_cleared 0, greens_docked 2,
  reds_killed 0, whales_killed 0}.
- **Claim XP from the house** was offered in the claim panel and
  clicked. The house re-simulated the retired run and answered
  `issued`: "Reward written to the ledger: XP 0 → 4 (level 1)".
- The xp_gain landed on the testnet trail: tx
  `935F7EB801F31B232E0F232372896577A64282E4C4D3ECD3A9FCA343F68EE7E6`,
  ledger 819148, xp 4 — exactly 2 × the 2 docked greens.
  Doorprobe's sheet after: XP 4, EVENTS 2.
- Independent agreement: `tools/claimcheck.mjs` replayed the
  same claim through the lab path and printed the identical
  result — the retired run replays exactly in both replay
  implementations.

## Config-gate fix — FORMAT D prefix verification (2026-12-26)

The gate change of FORMAT.md's D amendment, built under Mike's
approval of 2026-12-26 13:57 PT. Pre-change source:
`rollbacks/2026-12-26-pre-configgate/`. Deployed
`deploy.py --write --network mainnet --route` (upload success,
domain attached); the deploy also created the KV namespace
`bloodcart-refusals` (080f00bacabe41a4ab379a863ff7ad1f) and
bound it as REFUSAL_LOG.

### Gate unit checks (offline, real worker functions)

The worker's own tables / canonical / deriveSheet /
resolveClaimConfig were extracted and driven in Node against a
synthetic trail shaped exactly like Terramike's (his genesis
rolls; xp_gain 300, 25 boss_kill, xp_gain 210, 19 boss_kill =
47 entries, 1610 XP):

- sheet@46 = {Mage, Ember, 7, STR 93, DEX 15, VIT 56, INT 30,
  WIS 26, LUK 8}; sheet@47 = STR 95 / VIT 57 — the diagnosis's
  fingerprint to the digit.
- Every prefix 1..47 verifies, stamped (via "height") and
  unstamped (via "prefix"); the height-less 46-config resolves
  at heights [46]; a wrong stamp falls through to the search.
- Bogus STR 94, tampered level 8, tampered ability: refused.
- A second small Knight trail verifies at every prefix.
- ALL PASS.

### Live rehearsal — testnet, Doorprobe

Player rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV (Doorprobe, Mage,
Ember, lvl 1, config STR 5 / DEX 9 / VIT 6 / INT 14 / WIS 11 /
LUK 5). Session lab-minted in-process from the lab-held secret
(never printed). Runs were generated by driving the real core
the way the host logs it (passive play, retire after 2 docked
greens; 946–983 steps), and each generated result was first
reproduced exactly by tools/claimcheck.mjs.

- **A — stamped at the current height (2):** verdict `issued`,
  config_check {via "height", heights [2]}, XP 4 → 8.
  xp_gain tx `6F1F78620AC7FFCAE6CE8BFA4721F87561C0FE8E795A015E8B4B9246C382A40D`,
  ledger 819961.
- **B — stamped height 2, trail grown to 3:** verdict
  `issued`, config_check {via "height", heights [2]},
  XP 8 → 12. xp_gain tx
  `0C8AAA61E33E7DC08FEDB8AF16F068EF4A87793A47A22D347E92FBB0E41B054F`,
  ledger 819963.
- **C — no height (the backward path):** verdict `issued`,
  config_check {via "prefix", heights [1,2,3,4]}, XP 12 → 16.
  xp_gain tx
  `0FF6BEA21EC3A503434F414F91F8EB68376A2541D32D2D34B5EB72D4CBBC8A3A`,
  ledger 819965.
- **D — bogus config (STR 99):** verdict `refused`, reason
  "config mismatch on STR", derived = the true config. The
  refusal record stands in the KV ring, read back with
  read_refusals.py: door "signin-v1.3", stage "config",
  claimed_config STR 99, derived_config STR 5,
  claimed_result {score 10, waves 0, docked 2, reds 0,
  whales 0}, replayed_result null, steps {count 983,
  sha256 3fb95d80774843d1d2f8bdc191c62873d04be1df1056c701257418c230e866bc}
  — digest only, no steps, no session.
- Doorprobe after: XP 16, LEVEL 1, EVENTS 5.

### Mainnet — read-only after the deploy

GET /sheet for Terramike rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52:
verdict "ok", 1610 XP, LEVEL 7, EVENTS 47, STR 95 / VIT 57 —
the mainnet trail exactly as its owner left it. No mainnet
claim, creation, or write of any kind ran in this build; the
saved claim from the refused run is Mike's tap-through.
