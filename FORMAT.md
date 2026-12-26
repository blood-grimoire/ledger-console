# BLOODCART/1 — The Ledger Cartridge Format

Version 1. Spike status. Testnet only.

A cartridge is a trail of transactions on an XRPL ledger.
The trail holds one character.
The character lives on the ledger.
Any loader that follows this format reads the same character.

## 1. Trail entries

A trail entry is a transaction.
The transaction carries one Memo.
The Memo has a MemoType.
The MemoType is the ASCII string `BLOODCART/1`.
XRPL stores memos as hex.
The MemoType hex is `424C4F4F44434152542F31`.
The MemoData is the encryption envelope, hex encoded.
Section 5 defines the envelope.

A loader scans one account's transaction history.
The loader keeps the transactions that carry a `BLOODCART/1` memo.
The loader orders the entries by ledger index, then by position in the ledger.
The loader decrypts each entry in that order.
The decrypted records form the character's event list.

## 2. Entry kinds

The format has two entry kinds.

A GAME-ISSUED entry is a Payment.
The sender is the game's account.
The destination is the player's account.
The amount is 1 drop.
A game-issued entry is the canon progression record.
The player cannot forge the game's signature.
Progression trust rests on game-issued entries.

A SELF-SAVE entry is an AccountSet.
The sender is the player's own account.
A self-save entry is a checkpoint.
The player holds the pen for a self-save.
A player can fork their own self-save history.
A loader must not grant progression from a self-save alone.
The spike's derivation counts every event's experience.
The spike is a proof of shape, not a production trust rule.
A production loader counts experience from game-issued entries only.

## 3. The event record

Decryption yields one event record.
A record is a JSON object.
The record has six keys.
The keys appear in this exact order: `v`, `seq`, `kind`, `type`, `data`, `prev`.
The JSON is compact.
The JSON has no whitespace.
The JSON encoding is UTF-8.
This byte shape is the canonical form.
Hashes and signatures in this format cover the canonical form.

The fields are:

- `v` is the number 1.
- `seq` is the record's position in the trail.
  The first record has `seq` 0.
  Each later record adds 1.
- `kind` is the string `game` or the string `self`.
- `type` is the event type.
  Section 4 lists the types.
- `data` is an object.
  The shape of `data` depends on the type.
  Section 4 states each shape.
  The keys of `data` appear in the order Section 4 lists them.
- `prev` is a 64-character lowercase hex string.
  `prev` is the SHA-256 hash of the previous record's canonical bytes.
  The first record's `prev` is 64 zero characters.

The chain verifies over plaintext.
A loader decrypts every record first.
The loader then checks each `prev` against the hash of the record before it.
A record whose `prev` does not match breaks the chain at that record's `seq`.
A trail with a broken chain does not load.
The loader reports the failing `seq`.

## 4. Event types

The spike defines six types.

### genesis

The `genesis` record creates the character.
It has `seq` 0.
Its `data` is `{"name": NAME, "class": CLASS}`.
NAME is the character's name.
CLASS is the character's class.
The spike defines one class: `Knight`.

### xp_gain

Its `data` is `{"xp": N}`.
N is a non-negative integer.
The event grants N experience points.

### level_grant

Its `data` is `{"xp": N}`.
The game grants N experience points as a level award.
The derivation treats `level_grant` experience like `xp_gain` experience.

### boss_kill

Its `data` is `{"xp": N, "boss": NAME}`.
The event grants N experience points.
The event also grants the stat bonus in Section 6.

### item_found

Its `data` is `{"xp": N, "item": NAME, "stat": STAT, "amount": M}`.
The event grants N experience points.
The event adds M to the stat STAT.
STAT is one of the six stat names in Section 6.

### checkpoint

Its `data` is `{}`.
A checkpoint grants nothing.
A checkpoint marks a self-save point in the trail.
In the spike, the checkpoint is the self-save entry.

## 5. The encryption envelope

The envelope protects the record's contents.
The trail's existence is public.
The trail's timing is public.
Only the contents are encrypted.

### The key

The key comes from a wallet signature.
The player signs one fixed message with their wallet key.
The message is the ASCII string `BLOODCART-KEY v1`.
The key is SHA-256 of the 64 raw signature bytes.
The key is 32 bytes.
The key suits AES-256.

The signature is a capability.
Any party that holds the signature derives the key.
Any party that holds the signature opens the cartridge.
A signature must never be printed.
A signature must never be committed to a repository.
A signature must never appear in a record or a report.

Ed25519 signatures are deterministic.
One key and one message yield one signature, every time.
The spike proves this for a locally held Ed25519 key.
The spike does not test Xaman.
The spike does not test secp256k1.
Section 9 lists both as open checks.

### The envelope bytes

Encryption is AES-256-GCM.
The nonce is 12 random bytes.
The nonce is fresh for every entry.
The envelope is: nonce (12 bytes), then ciphertext, then the GCM tag (16 bytes).
The MemoData is the uppercase hex of the envelope bytes.

The spike's envelope runs in the host.
The host uses WebCrypto in the browser and an AES-GCM library in the tooling.
The envelope does not use Blood crypto.
A Blood-native envelope is future work.

## 6. Derived stats

Stats are derived, never stored.
A loader computes the sheet from the event list.
Two loaders that follow this section compute the same sheet.

### Experience

Total XP is the sum of `data.xp` over every record that carries `xp`.
The types `xp_gain`, `level_grant`, `boss_kill`, and `item_found` carry `xp`.
The types `genesis` and `checkpoint` carry no `xp`.

### Level

Level thresholds use one formula.
The XP needed to reach level L is `50 * (L*(L+1)/2 - 1)`.
Level 2 needs 100 XP.
Level 3 needs 250 XP.
Level 4 needs 450 XP.
Level 5 needs 700 XP.
Level 10 needs 2700 XP.
A character's level is the highest L whose threshold the total XP meets.
A character with 0 XP is level 1.

### The six stats

The six stats are STR, DEX, VIT, INT, WIS, LUK.

The Knight base row is: STR 10, DEX 6, VIT 9, INT 4, WIS 5, LUK 5.

Each level above 1 adds the Knight per-level row.
The per-level row is: STR +2, DEX +1, VIT +2, INT +0, WIS +1, LUK +0.
The row applies (level - 1) times.

Each `boss_kill` adds STR +2 and VIT +1.

Each `item_found` adds its `amount` to its named stat.

No other event changes a stat.

### The character sheet

A loader renders one sheet.
The sheet holds: name, class, XP, level, the six stats, and the event count.
The sheet also holds the event log in `seq` order.
The sheet holds the chain verdict.
A broken chain yields no sheet.

## 7. The reference core

The repository carries a Blood package named `blood-cartridge`.
The package holds the reference derivation.
The core takes the decrypted records as text, one canonical record per line.
The core verifies the chain.
The core derives the sheet.
The core prints the sheet as text lines.
The core compiles to WebAssembly with zero host imports.
A loader runs the core and renders its output.
A loader does not re-derive stats in host code.

## 8. What the spike proves

The spike proves the format end to end on XRPL testnet.
The spike uses two throwaway accounts.
The spike uses a locally held Ed25519 key.
The spike proves signature determinism for that key.
The spike proves a real trail on a real ledger.
The spike proves the Blood core and an independent recomputation agree.
The spike proves a loader window renders the character from the ledger.

## 9. Open items

- Xaman sign-to-derive is untested.
  The pattern needs a Xaman signature over the fixed message.
  The check is: two Xaman signatures, one derived key, one opened cartridge.
- secp256k1 sign-to-derive is unproven.
- A player can fork their own self-save history.
  This limit is inherent to self-saves.
- Trail metadata is public.
  The ledger shows the entries, the accounts, and the times.
- The envelope is host cryptography in the spike.
  A Blood-native envelope is future work.
- The format is testnet only.
  No mainnet cartridge exists.
  No mainnet cartridge is authorized.

---

# Amendment — Version 1.1

This amendment is appended.
The text above stands unrewritten.
Where this amendment and the text above disagree, this amendment governs.
Aldric's version 1 trail derives under this amendment exactly as it
derived under version 1.
The backward-read proof is part of this amendment's evidence.

## A1. Genesis, version 1.1

A version 1.1 `genesis` record carries the character's rolled base stats
and starting ability.
Its `data` is
`{"name": NAME, "class": CLASS, "stats": STATS, "ability": ABILITY}`.
The keys of `data` appear in that order.
STATS is an object with six keys in this order:
`STR`, `DEX`, `VIT`, `INT`, `WIS`, `LUK`.
Each value is an integer.
The house rolled each value inside the published range for the class.
Section A2 publishes the ranges.
ABILITY is the class's starting ability name from Section A2.

A genesis without `stats` is a version 1 genesis.
It derives by the version 1 rules.
The version 1 rules are the class base row of Section 6 and the class
per-level row.
Only the Knight has a version 1 base row.
A statless genesis of another class derives with the Knight rows.
The version 1 core did this for every class.
Version 1.1 keeps that fallback.

## A2. Classes, rolls, and per-level rows

The format defines four classes.
The house rolls each stat at issuance.
A roll is an integer from the low end to the high end of the band,
both ends included.

| Class  | STR    | DEX    | VIT    | INT    | WIS    | LUK    | Ability    |
|--------|--------|--------|--------|--------|--------|--------|------------|
| Knight | 12–17  | 5–9    | 11–16  | 3–6    | 5–9    | 4–8    | Bulwark    |
| Rogue  | 8–13   | 13–18  | 7–11   | 5–9    | 6–10   | 10–15  | Shadowstep |
| Mage   | 4–7    | 7–11   | 6–10   | 13–18  | 10–14  | 5–9    | Ember      |
| Cleric | 7–11   | 5–9    | 9–13   | 8–12   | 12–17  | 6–10   | Mend       |

Each level above 1 adds the class per-level row.
The row applies (level − 1) times.

| Class  | STR | DEX | VIT | INT | WIS | LUK |
|--------|-----|-----|-----|-----|-----|-----|
| Knight | +2  | +1  | +2  | +0  | +1  | +0  |
| Rogue  | +1  | +2  | +1  | +0  | +1  | +1  |
| Mage   | +0  | +1  | +1  | +2  | +2  | +0  |
| Cleric | +1  | +1  | +1  | +1  | +2  | +0  |

The derivation is: sheet stat = base + per-level × (level − 1)
+ boss and item modifiers from Section 6.
The base is the genesis roll for a version 1.1 genesis.
The base is the class base row for a version 1 genesis.
Experience and level follow Section 6 unchanged.

The roll is house-rolled.
The house generates each value with a cryptographic random source at
issuance.
The values stand inside the encrypted genesis entry.
A loader verifies each rolled value inside its published band.
A roll outside its band breaks the sheet's claim, and a loader must
refuse the character.
The fairness of the house's random source is not verifiable in
version 1.1.
A commit-reveal roll is named as future hardening.
It is not built here.

When the genesis carries an ability, the core prints one more line,
`ABILITY <name>`, after the `CLASS` line.
When it does not, the core output is the version 1 output, byte for byte.

## A3. The session sheet

A loader that opens a cartridge holds a session sheet.
The session sheet holds: the wallet address, name, class, XP, level,
the six stats, the ability, and the event count.
The ability is the genesis ability.
A version 1 genesis names no ability.
For a version 1 character the session ability is the class's starting
ability from Section A2.
The session sheet lives in page memory only.
Closing or locking the loader clears the session sheet.
The sheet is never persisted unencrypted.
The signature is never retained after key derivation.

## A4. The STAT→GAME mapping (Major Blood)

This section binds the game Bloodhook Defense.
The table is the law for the game and for any verifier.
The mapping applies only when a session sheet exists.
With no session sheet, the game runs exactly as before this amendment.
The character modifies the run.
The game does not change for the characterless.

| Source | Game effect |
|--------|-------------|
| VIT | Hull points: full hull = 80 + 2 × VIT |
| STR | Shot damage: 0.6 + 0.04 × STR, plus +1 per shop damage level |
| DEX | Fire rate × (0.85 + 0.025 × DEX), on top of the shop rate |
| DEX | Keyboard sight speed × (0.85 + 0.025 × DEX) |
| LUK | Critical chance: (2 + LUK) percent per shot hit, double damage |
| LUK | Pay bonus: a docked green pays amount + floor(amount × LUK / 100) extra |
| INT | Ability power: Ember burn, Bulwark charges, Mend rate |
| WIS | Ability cooldown: Bulwark re-arm, Shadowstep dash |

The abilities in game terms:

- Bulwark (Knight). The shield holds charges.
  Max charges = 1 + floor(INT / 12).
  The shield starts full at run start.
  A red or whale dock with charges above 0 consumes one charge and
  deals no damage.
  A shielded dock does not count as a leak.
  One charge re-arms every max(45 − WIS, 20) seconds of play.
- Shadowstep (Rogue). A dash verb moves the sight to the opposite lane:
  aim x becomes 70 from the left half, 30 from the right half.
  Dash cooldown = max(10 − WIS / 2, 4) seconds.
- Ember (Mage). A shot hit ignites the hook for 3 seconds.
  Burn damage = 0.2 + 0.05 × INT per second.
  A burn kill resolves like a shot kill.
- Mend (Cleric). During play, hull regenerates
  0.15 + 0.04 × INT per second, up to full hull.
  Mend and Ember are continuous and have no cooldown.
  WIS governs the two cooldowns above.

## A5. Runs, claims, and rewards

A run is a seed, a character config or none, and an ordered input log.
The input log entries are:
`["s", dt, aim_x, aim_y, firing]` for one core step,
`["n"]` for the next verb,
`["b", which]` for a shop buy,
`["d"]` for a dash.
`dt` is the exact step seconds handed to the core.

A claim is one JSON object:
`{"v":1,"kind":"majorblood-claim","player":ADDRESS,"seed":N,
"config":CONFIG or null,"steps":[...],"result":RESULT}`.
CONFIG is `{"class":CLASS,"ability":ABILITY,"level":N,
"STR":n,"DEX":n,"VIT":n,"INT":n,"WIS":n,"LUK":n}`.
RESULT is `{"score":N,"waves_cleared":N,"greens_docked":N,
"reds_killed":N,"whales_killed":N}`.
`waves_cleared` counts waves ended, that is, entries into the shop.

The house re-simulates the run with the deterministic core.
The house uses the config it derives from the player's own trail.
The claim's config is a cross-check, never the source.
The five result fields must match the re-simulation exactly.
A mismatch is a refusal.
The house records the refusal and issues nothing.

Rewards land as game-issued entries, chained in order:
one `xp_gain` entry with xp = 10 × waves_cleared + 2 × greens_docked,
then one `boss_kill` entry per whale killed, each
`{"xp": 25, "boss": "The Whale"}`.
A run that earns zero total issues no entries.

## A6. Creation

A player starts a character in the loader.
The player gives a name, a class, a wallet address, and the signature
over the fixed message of Section 5.
The loader builds a creation request:
`{"v":1,"kind":"bloodcart-create","name":NAME,"class":CLASS,
"player":ADDRESS,"signature":HEX}`.
The request travels to the house out of band.
The house rolls the stats, builds the genesis, encrypts it under the
key the signature derives, and issues it as a game-issued Payment to
the player's address.
The character exists from that ledger moment.
In this build the house is a runner script on the court's bench.
The production house is the Bloodlock judge service.
The runner is its stand-in, and the record says so.
A networked house endpoint is future work.

---

# Amendment — Version 1.2

This amendment is appended.
The text above stands unrewritten, including the version 1.1 amendment.
Where this amendment and the earlier text disagree, this amendment
governs.
Aldric's, Sable's, and Mira's trails derive under this amendment
exactly as they derived before it.
This amendment changes how the key is derived.
It changes nothing about the trail, the envelope, or the sheet.

## B1. Two derivations, both named

The format now names two key derivations.

The first is the MESSAGE derivation.
Its name is `bloodcart-key/message-v1`.
The player signs the fixed message of Section 5, the ASCII string
`BLOODCART-KEY v1`.
The key is SHA-256 of the 64 raw signature bytes.
Section 5 states this derivation.
Aldric, Sable, and Mira derive under it.
It stands as the legacy lab scheme.
Lab characters keep opening under it.

The second is the CEREMONY derivation.
Its name is `bloodcart-key/ceremony-v1`.
The player signs one fixed template transaction, sign-only, and the
key is SHA-256 of the transaction signature bytes.
Section B2 states the template.
Section B3 states the ceremony.
New characters derive under the ceremony derivation.
The ceremony derivation is the production scheme.
It works on any XRPL network, testnet or mainnet, because it never
depends on a network at all: the template transaction is never
submitted, so no ledger ever sees it, and no network reset can take
the character's key away.
The character binds to the player's real wallet.
The wallet is the key.
There is nothing to save and nothing to lose.

## B2. The ceremony template

The template is a transaction that is never submitted.
It exists only to be signed.
Every field is fixed.
The fields are:

- `TransactionType`: `Payment`
- `Account`: the player's own address
- `Destination`: the house account address of the active network
- `Amount`: `"1"` (1 drop)
- `Fee`: `"10"` (10 drops)
- `Sequence`: `0`
- `Flags`: `2147483648` (`tfFullyCanonicalSig`)
- `SigningPubKey`: empty at construction
- `Memos`: exactly one Memo, with
  `MemoType` = the hex of the ASCII string `BLOODCART-KEY`, and
  `MemoData` = the hex of the ASCII string `v1`

No other field is present.
Because every field is fixed, including the explicit `Sequence` of 0,
the unsigned blob for a given player and house is one fixed byte
string, on every network, forever.
A loader constructs the template for the player's address.
The player signs it in their wallet, sign-only.
The transaction is NEVER submitted.
Submitting it is neither needed nor wanted; the signature is the
whole product of the ceremony.

## B3. The ceremony

The ceremony is a procedure, not a possession.
It runs in four steps.

1. The loader builds the template of Section B2 for the player's
   address and shows the unsigned blob.
2. The player signs the blob in their own wallet, sign-only, and
   hands the signed blob back to the loader.
3. The loader decodes the signed blob and verifies every field
   against the template for that account: transaction type,
   destination, amount, fee, sequence, flags, memo, and account.
   The loader also checks that the signing key belongs to the
   entered address.
   A blob with any field altered from the template is refused, with
   a plain reason.
   A blob signed by a different key than the entered address is
   refused.
4. The loader extracts the `TxnSignature`, derives the key as
   SHA-256 of the `TxnSignature` bytes, and discards the blob and
   the signature.
   The signature is not retained after key derivation.
   The session discipline of Section A3 applies unchanged: the
   derived key and the session sheet live in page memory only, and
   locking or closing the loader clears them.

Ed25519 signatures are deterministic by construction.
The same wallet signing the same template yields the identical
signature, hence the identical derived key, on demand, forever.
Re-running the ceremony with the same wallet reproduces the key.
That is how a player returns: not by presenting something they
saved, but by signing again.
Nothing is stored between runs.
There is nothing to lose.

For secp256k1 wallets the same template and the same derivation
apply.
Determinism for secp256k1 rests on the signing wallet producing
deterministic signatures (RFC 6979), as XRPL signing libraries do.
The lab proof for secp256k1 stands or falls on its own evidence;
until it is run, secp256k1 ceremony determinism is claimed as
designed, not as proven.

## B4. Creation under the ceremony

A creation under the ceremony derivation follows Section A6 with
one change.
The player runs the ceremony of Section B3 first.
The creation request carries the ceremony-derived key instead of a
message signature:

`{"v":1,"kind":"bloodcart-create","name":NAME,"class":CLASS,
"player":ADDRESS,"derivation":"ceremony-tx-v1","ceremony_key":HEX}`

`ceremony_key` is the lowercase hex of the 32-byte derived key.
The house rolls the stats, builds the genesis, encrypts it under
that key, and issues it as a game-issued Payment to the player's
address, exactly as Section A6 states.
The house holds the ceremony key under the same discipline the lab
already keeps for message signatures: mode-600 lab files only,
never printed, never committed.

A house endpoint may instead accept the signed ceremony blob
itself, decode and verify it against the template exactly as
Section B3 step 3 states, extract the `TxnSignature`, and derive
the key itself.
Both shapes carry the same key.
The request shape above is the one the bench runner takes.

A creation request that carries a `signature` and no `derivation`
is a message-derivation creation under Section A6, unchanged.
The two derivations' characters coexist.
A loader opens a message-derivation character by the legacy
paste-signature path, and a ceremony character by re-running the
ceremony.
The loader labels the legacy path as the lab path.

## B5. What this amendment does not change

The trail format of Sections 1 to 4 is unchanged.
The envelope of Section 5 is unchanged; only the key's source
gains a second derivation.
The derivation of the sheet in Section 6 and Sections A1 and A2
is unchanged.
The session sheet of Section A3 is unchanged.
The claim loop of Section A5 is unchanged.
The open items of Section 9 stand, narrowed by one: the ceremony
removes the dependence on a message-signing surface, because every
XRPL wallet can sign a transaction.
Xaman transaction sign-to-derive under the ceremony is still
untested in the lab; the check is the same shape as Section 9's:
two signatures, one derived key, one opened cartridge.

---

# Amendment — Version 1.3

This amendment is appended.
The text above stands unrewritten, including versions 1.1 and 1.2.
Where this amendment and the earlier text disagree, this amendment
governs.
Aldric's, Sable's, Mira's, and Primus's trails derive under this
amendment exactly as they derived before it.
This amendment changes how a real-wallet player enrolls.
It changes nothing about the trail, the chain, or the sheet.

## C1. Why this door exists

The ceremony derivation of version 1.2 was tested against Xaman
after version 1.2 was written.
The test record stands in the Grimoire book
(strategy/XAMAN-CEREMONY-TEST-2026-12-26.md, with addenda).
The ceremony's cryptography held: Xaman signs the pinned template
deterministically, attested by Xaman's own console error log.
The unlock leg failed on a platform rule: one signed transaction
resolves one sign request (Xaman error 813).
A re-ceremony's signed blob can never be attached to a second
payload, so a loader can never fetch it.
Separately, Zora's verdict (BC-K2) named that the version 1.2
creation path hands the derived key to the house.
A key the house holds is a capability the house holds.

Mike's ruling of 2026-12-26 answers both.
Real-wallet enrollment moves to the front door of this amendment:
prove it is your wallet, and you are in.
The player holds no key, saves no key, and loses no key.
There is no key.

## C2. The front door: claim, proof, match

Enrollment runs in three steps.

1. The claim. The player gives the loader a wallet address.
   The address is a claim, not a proof.
2. The proof. The house creates one Xaman SignIn payload for the
   claim: `txjson` is exactly `{"TransactionType": "SignIn"}`,
   `options` is `submit: false` and `expire: 5`.
   This is the shape eLudu5's wallet link proved in production.
   The player approves the sign-in in Xaman.
   A SignIn is not a transaction.
   Nothing is submitted, nothing is spent.
3. The match. The house reads the payload back.
   The proof completes only when the payload stands resolved and
   signed AND its returned account equals the claimed address,
   character for character.
   A proof of a different account is a refusal.
   A pending, cancelled, or expired payload is not a proof.

The door test of 2026-12-26 stands as this section's evidence:
a SignIn in this shape resolved signed in 78 seconds, first
attempt, in the production Xaman application.

## C3. Plaintext entries under this door

A trail written under this amendment carries its records in the
open.
The MemoData of a `BLOODCART/1` entry is the uppercase hex of the
record's canonical bytes themselves (Section 3).
There is no envelope and no key.
The chain of Section 3 verifies over the plaintext exactly as
before: each `prev` is the SHA-256 of the previous record's
canonical bytes.
Any reader can verify the chain and derive the sheet.
Reading a character under this door needs no credential.

Why no encryption leg: the trail's existence, timing, and
accounts were always public (Section 9).
Versions 1 to 1.2 encrypted the contents only because a key
existed as a by-product of the credential.
A character record holds game facts — a name, a class, rolled
stats, experience.
None of it is a secret.
What the door gates is control, not confidentiality: creating a
character and claiming rewards require the proof of Section C2,
and progression still lands only as game-issued entries
(Section 2).
The house holds no player key under this door, because no player
key exists.
BC-K2 does not arise.

## C4. The enrollment record

The genesis transaction of a character enrolled under this
amendment carries a second memo.
Its MemoType is the ASCII string `BLOODCART-ENROLL/1`.
Its MemoData is the uppercase hex of a UTF-8 JSON object.
The object is compact, and its keys appear in this order:
`v`, `kind`, `door`, `player`, `name`, `class`, `signin_uuid`,
`signin_txid`, `house`, `network`.
The values are:

- `v` is the number 1.
- `kind` is the string `bloodcart-enrollment`.
- `door` is the string `signin-v1.3`.
- `player` is the enrolled address.
- `name` and `class` are the character's name and class, as
  rolled at Section C6.
- `signin_uuid` is the UUID of the SignIn payload whose proof
  enrolled this address.
- `signin_txid` is the transaction ID Xaman returned for that
  SignIn: the proof reference.
- `house` is the issuing house account.
- `network` is `mainnet` or `testnet`.

The genesis record itself keeps the version 1.1 shape of
Section A1 exactly: `{"name", "class", "stats", "ability"}`.
The reference core derives a version 1.3 character exactly as it
derives a version 1.1 character.
The enrollment memo is evidence, not derivation input.
A loader verifies each rolled value inside its published band,
exactly as Section A2 states.

## C5. Sessions

A completed proof establishes a house session.
The session is a house-issued token.
The token binds one address and one network, and carries an
expiry two hours after issue.
The house signs the token with a house-held secret (HMAC).
The token is a bearer credential for the session's address
only.
Creation under Section C6 requires a live session.
A claim under Section C7 requires a live session whose address
equals the claim's player.
Reading requires no session.
Locking or closing the loader discards the session.
A later visit proves the wallet again and takes a fresh
session.
Nothing about the session is written to the ledger.

## C6. Creation under this door

A creation request under this door is:
`{"v":1,"kind":"bloodcart-create","door":"signin-v1.3",
"session":TOKEN,"name":NAME,"class":CLASS}`.
The house verifies the session, takes the address from the
session, and rolls the stats inside the published bands of
Section A2 with a cryptographic random source, exactly as
before.
The house issues the genesis as one game-issued Payment to the
player's address, carrying the plaintext genesis record of
Section C3 and the enrollment memo of Section C4.
The character exists from that ledger moment.

One live character per address.
An address that already carries any `BLOODCART/1` trail, under
any version of this format, is refused a second genesis.
The creation cap of the house rules stands: one creation per
address per day.

## C7. Claims under this door

Section A5 stands, with one change: the credential is the
session of Section C5.
The house derives the sheet from the player's own plaintext
trail — no key is needed, because the trail is open — and
cross-checks the claim's config against it, never the reverse.
The house re-simulates the run.
The five result fields must match exactly.
Rewards land as game-issued plaintext entries, chained in
order: one `xp_gain`, then one `boss_kill` per whale, exactly
as Section A5 states.
The claim cap stands: ten verified claims per address per day.

## C8. Coexistence

Characters enrolled under earlier versions remain readable
under their versions.
Aldric, Sable, and Mira (testnet) derive under
`bloodcart-key/message-v1`.
Primus (mainnet) derives under `bloodcart-key/ceremony-v1`.
Their trails are encrypted and open by their own paths.
This amendment governs real-wallet enrollment from its
adoption.
The ceremony and message derivations are not extended to new
real-wallet characters.
A loader that meets a plaintext trail reads it with no
credential.
A loader that meets an encrypted trail uses the earlier paths
and labels them as what they are: the lab paths.

# Amendment — A5 step vocabulary: the retire entry (2026-12-26)

This amendment is appended.
The text above stands unrewritten, including Section A5.
Where this amendment and the earlier text disagree, this
amendment governs.

Section A5's input log gains one entry kind:
`"r"` for a retire.
A retire is the player ending the run on purpose, from play
or from the shop.
The core moves the run to its over phase at that exact point
in the log; the tallies stand as they are, no randomness is
consumed, and no tally moves.
A claim whose log ends in a retire is an ordinary claim:
the house re-simulates the log, the retire included, and
the five result fields must match exactly, as A5 states.
A log that never carries a retire replays exactly as it did
before this amendment — the retire verb is never invoked on
such a log, and the characterless and character paths are
byte-identical to the pre-amendment core, proven over
54,184 scripted operations at the amendment's build.

# Amendment — Claim config heights: prefix verification (2026-12-26)

This amendment is appended.
The text above stands unrewritten, including Sections A5,
C5, and C7.
Where this amendment and the earlier text disagree, this
amendment governs.

## D1. The defect this amendment answers

A claim's config is derived from the player's trail at the
height the trail had when the sheet was read.
Reward entries land one by one — the `xp_gain` first, its
`boss_kill` entries after — so a sheet read while a previous
claim's entries were still landing is the sheet of a PREFIX
of the trail.
Section C7's cross-check compared the claimed config against
the derivation of the trail as it stood at claim time.
That target moves while entries land, and the gate refused
an honest run before any replay ran:
on 2026-12-26 a mainnet claim ran under the sheet of a
46-event prefix (STR 93, VIT 56 — one `boss_kill` short) and
was refused against the 47-event derivation (STR 95,
VIT 57), the gate naming STR, the first differing stat.
The run was honest; the sheet was a legitimate derivation
of a real prefix; only the comparison was wrong.
Sim drift was ruled out by the diagnosis: the house replay
drives the same core the client runs, and same-config
replays are bit-identical.

## D2. The height field

A claim MAY carry `height`: the number of entries in the
trail the claim's config was derived from — the `events`
count of the session sheet the game applied (Section A3).
The game stamps it from the sheet it applied to the run.
The loader stamps it onto a pasted claim that lacks one,
from the sheet it holds open for that address; a stamp the
game already made is never overwritten.
A claim without `height` is a legacy claim under D3.
The field is a claim field, not a record field: it never
appears on the trail.

## D3. Prefix verification at the house

The config gate now verifies the claimed config against a
prefix of the player's own trail, in this order, after the
credential (session or ceremony) has verified and before
any replay:

- Stamped: the house derives the sheet from the first
  `height` entries of the trail.
  If that derivation's config equals the claimed config,
  the claim proceeds and the replay runs under the claimed
  config.
- Unstamped, or stamped but not matching at its height:
  the house derives the sheet at every prefix height.
  The claim proceeds — under the claimed config — if and
  only if the claimed config is the derivation of at least
  one prefix.
  Every matching prefix derives that same config by
  construction, so the verified config is unique; the
  matched heights are reported in the verdict
  (`config_check`) and in the refusal record of D4.
- A config that is the derivation of NO prefix of the
  player's trail is refused, exactly as before this
  amendment.
  The refusal names the first stat, in the sheet's config
  order, at which the claimed config differs from the
  full-trail derivation, and reports the derived configs
  it was checked against.

Section C7's sentence — the house "cross-checks the claim's
config against it, never the reverse" — is read through
this amendment: the cross-check is against the trail at the
height the claim declares (or the unique prefix it matches),
not only against the trail as it stands at claim time.
Nothing else in C7 changes: the house still re-simulates
the run, the five result fields must still match exactly,
and rewards still land as A5 states.

## D4. Refusal records

Every claim refusal at the config gate or at the replay
stage is recorded durably at the house (a KV ring, capped
per network; the success path's logging is unchanged).
A record carries: the timestamp, the player, the network,
the door, the stage and the reason, the claimed config and
the claimed height (or its absence), the derived configs
the claim was checked against, the claimed result, the
replayed result when a replay ran, and the step count with
a SHA-256 of the steps payload.
A record never carries the steps themselves — a long run's
claim runs to roughly a million characters — and never a
session, a signature, or a key.
Before this amendment a refusal left no trace at the house,
and the refusal this amendment answers had to be diagnosed
from arithmetic alone.
The log is read with `house-worker/read_refusals.py`; it has
no public endpoint.
