# bloodcart-house — the Blood Cartridge house endpoint

Cloudflare Worker productizing the lab house (tools/house.py +
tools/claimcheck.mjs) for BLOODCART/1 (FORMAT.md v1.1 + the v1.2
template-transaction credential).

- Routed: https://house.bloodgrimoire.com (go-live mandate 2026-12-26)
- Test route: https://bloodcart-house.terramike.workers.dev
- **mainnet = primary** · **testnet = rehearsal**

## Endpoints

- `GET /` — service info, profiles, caps.
- `GET /checks/mainnet` — read-only mainnet checks (server_info,
  house account_info). Spends nothing.
- `POST /signin/start` — FORMAT v1.3 front door: `{address,
  [network]}` creates a Xaman SignIn payload (`txjson`
  `{"TransactionType":"SignIn"}`, options submit:false + expire:5)
  and returns `{uuid, sign_url, qr_png}`.
- `GET /signin/status?uuid&address[&network]` — polls the payload.
  A session is issued ONLY when the payload stands resolved and
  signed AND its returned account equals the claimed address
  (FORMAT C2: claim, proof, match). The response also reports
  whether a character already exists for the address.
- `GET /sheet?address[&network]` — public rebuild: the v1.3 sheet
  derived from the plaintext trail, or the `legacy-encrypted` /
  `none` verdicts. Reading needs no credential (FORMAT C3).
- `POST /create` with `{session, name, class}` — the v1.3 creation:
  the address comes from the verified house session; stats roll in
  the A2 bands; the genesis is a PLAINTEXT record plus the
  `BLOODCART-ENROLL/1` enrollment memo (FORMAT C4/C6). An address
  carrying any BLOODCART/1 trail is refused a second genesis.
- `POST /claim` with `{session, ...}` — the v1.3 claim: the claim's
  player must equal the session's proven address; the sheet derives
  from the plaintext trail; replay and rewards as below, issued as
  plaintext entries (FORMAT C7).
- `POST /create` — `{name, class, address, signature_hex | template_blob,
  [public_key], [network]}`. Verifies the credential against the
  account's Ed25519 master key, rolls stats inside the FORMAT A2 bands,
  builds + encrypts the genesis, issues it as a 1-drop Payment from the
  house account. Returns `{verdict, tx_hash, address, ...}`.
  Cap: 1 creation per address per day; an address with an existing
  trail is refused.
- `POST /claim` — the FORMAT A5 claim (`{player, seed, config, steps,
  result}`) or `{address, seed, inputs, result}`, plus a credential
  (`signature_hex` or `template_blob`) so the house can open the trail.
  The sheet is derived from the player's own trail, the claim config is
  cross-checked against it, the run is re-simulated with the
  deterministic Bloodhook Defense core inside the Worker, and rewards
  issue only on an exact match (xp_gain = 10 × waves + 2 × greens, then
  one boss_kill per whale). A mismatch is refused with claimed vs
  replayed. Caps: 10 verified claims/address/day, 200 issued
  entries/day global.

## Credentials (two shapes)

1. **Message signature** (lab shape): Ed25519 signature over the fixed
   message `BLOODCART-KEY v1`, hex in `signature_hex`.
2. **Template transaction** (A′ ceremony shape, FORMAT B2): a signed,
   never submitted Payment blob in `template_blob`. Every field is
   fixed and verified: TransactionType Payment; Destination = the
   active profile's house account; Amount "1"; Fee "10"; Sequence 0;
   Flags 2147483648 (tfFullyCanonicalSig); exactly one memo with
   MemoType hex("BLOODCART-KEY") and MemoData hex("v1"); Account = the
   player; SigningPubKey = the account master key; TxnSignature must
   verify; no other field may be present.
3. **Ceremony key** (FORMAT B4 shape): `derivation: "ceremony-tx-v1"`
   with `ceremony_key` — the loader ran the ceremony and presents the
   derived key directly. Nothing is signature-verified in this shape;
   the basis is recorded as "ceremony-key".

Either way, the cartridge key is SHA-256 of the 64 raw signature bytes.
**Signature handling:** the signature is used transiently in memory
only — to verify it and to derive the key — and is never logged,
stored, or retained beyond the call. Issuance logs record only the
verification basis ("message-signature" / "template-tx").

## Layout

- `src/worker.js` — routes, profiles, caps, credential verification,
  trail derivation (port of tools/recompute.py), claim replay (port of
  tools/claimcheck.mjs).
- `src/xrpl.js` — dependency-free XRPL support: base58, RIPEMD-160,
  BigInt Ed25519 (RFC 8032), binary codec for Payment+memos, blob
  decoder, JSON-RPC. Ed25519 accounts only.
- `src/gamewasm.js` — the game core for local runs (base64 + compile).
  At deploy time `deploy.py` replaces it with a shim re-exporting the
  `game.wasm` bundle module (Cloudflare forbids runtime Wasm
  compilation from bytes).
- `deploy.py` — Cloudflare upload (surrogate-auth pattern), NETWORK
  binding, workers.dev enablement, optional `--route` for
  house.bloodgrimoire.com.

## Secrets

House seeds exist only as Worker secrets (`HOUSE_SEED_TESTNET`,
`HOUSE_SEED_MAINNET`), set through the Cloudflare API from their lab
files. They are never printed, committed, or logged. Beta shape: cap
state is in-memory per isolate; the Bloodlock judge is the production
shape for anything of value.

The v1.3 door adds three more Worker secrets, set by
`set_secrets.py` from their lab files: `XAMAN_API_KEY` and
`XAMAN_API_SECRET` (the xrpl.blood app credentials, from
`cartridge-lab/xaman-app.json`) and `SESSION_SECRET` (the HMAC key
for house sessions; a copy stands in a mode-600 lab file). Xaman is
called DIRECTLY from the Worker with the declared User-Agent
`BloodGrimoire-House/0.1 (+https://bloodgrimoire.com)` — the egress
test of 2026-12-26 passed on the first creation, so the hermes-hq
relay branch in `xamanCall` (env `XAMAN_RELAY_URL` /
`XAMAN_RELAY_SECRET`) stands dormant and unconfigured.

See TEST-RECEIPTS.md for the full test record.
