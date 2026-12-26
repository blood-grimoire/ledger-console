# Provenance — the Ledger Console freeze

**Frozen:** 2026-12-26, on Mike Mingucci's ruling of 14:44 PT the same
day — *"save our cartridge loading and rewarding system as its own
thing that we can use in other ways and areas — our own ledger
console."*

This repo is a **freeze and packaging, not a rewrite**. Every file
below was copied byte-for-byte from its source and verified with
`cmp`/`diff -r` after copying; the only authored files are
`README.md` and this one, and the only adapted file is the loader
page, whose adaptations are named exactly, below. The live system was
not touched by the freeze: no deploys, no ledger writes, no changes to
any source repo.

## Freeze sources

| Source | State at the freeze |
|---|---|
| `blood-grimoire/blood-cartridge` | commit `a773ab67959a2aa93e429dda9ad6993d34f0f6ec` ("Claim config gate: prefix-verified configs (FORMAT D) + refusal log") — FORMAT, the reference core, the house worker, and the verification tools were copied from this tree. |
| House endpoint (live) | The deployed `bloodcart-house` Worker at https://house.bloodgrimoire.com was deployed from that same source in the config-gate build of 2026-12-26 (book record `strategy/CONFIG-GATE-FIX-2026-12-26.md`, grimoire `a5cc9e4`). The source frozen here is the source that was live. |
| `blood-grimoire/bloodhook-defense` | commit `afe7dcaaa11bf1ca001da4419df02ca4674048fd` — **referenced, not copied**: it holds the game whose claims the console verifies. Its deterministic core, `dist/game.wasm`, is 48,027 bytes, SHA-256 `a9a436339387f80584d8661c7f231ffa1e3f62c87e083c4968e1b539194af251`. The deployed house binds exactly those bytes as its replay module (see the gamewasm note below), and the live game page (`/play` on bloodgrimoire.com) is 94,537 bytes, SHA-256 `11793089df4dbfb7bbd3da45618ac2d48c83d02199c43ce4cec8a15a672008a9`. |
| SanguineOS desktop (live) | The loader's extraction source: the live desktop export, 779,060 bytes, SHA-256 `7ca6c592b22c919a33fafc19990e7331ddd4cfbe6dc0b95ea4bc8a75dfd398a6`, verified byte-identical at bloodgrimoire.com apex and www in the config-gate build. |

## File map

Copied byte-for-byte from `blood-cartridge@a773ab6`:

- `FORMAT.md` — from `FORMAT.md` (SHA-256 `4ebff14cd949b9b102b79b69248a575094246127827443710ef194ff8e5804f9`).
- `TRAIL.md`, `LICENSE` — from the repo root, unchanged.
- `core/` — from `main.blood`, `package.blood`, `build.sh`,
  `build/cartridge.wasm`, `web/exports.blood`, `web/package.blood`.
  The wasm is 48,337 bytes, SHA-256
  `8edf37810804573e35344aae2d791e402c9574b458d8ea74e67161d484676782`.
- `house-worker/` — the whole directory as it stands: `src/worker.js`
  (SHA-256 `322c9280386e8a4ba75b1254049e5c37d2f7e875e9ed53ff299d966cbd6cbb47`),
  `src/xrpl.js`, `src/gamewasm.js`, `deploy.py`, `read_refusals.py`,
  `set_secrets.py`, `README.md`, `TEST-RECEIPTS.md`, and the
  `rollbacks/` snapshots, unchanged.
- `tools/` — `recompute.py` (SHA-256
  `03ad1b4f0cbc72ee99e1e4c1342d625a1ee4223633b56edd84280589115a3ab3`),
  `claimcheck.mjs` (SHA-256
  `8d0c7903452f480a771b2ee983b9ae46e42ad1f30a07a66ddbe15d18a5f5f024`),
  and `cart.py` — the last because `recompute.py` imports it; a
  verification path that cannot run is not a path. The rest of the
  cartridge repo's lab tooling (`house.py`, `make_trail.py`,
  `corecheck.mjs`, `prove_determinism.py`) was *not* packaged; it
  remains in blood-cartridge.

### The gamewasm note

`house-worker/src/gamewasm.js` as frozen carries a *local-run* base64
embed of an earlier game core (46,269 bytes decoded). That is the file
as it stands in the source repo, frozen as-is on purpose: at deploy
time `deploy.py` discards the local embed and binds the game repo's
current `dist/game.wasm` (48,027 bytes, `a9a43633…` above) as the
Worker module, because Cloudflare forbids compiling Wasm from bytes
at runtime. The deployed house therefore replays with the current
core; the stale embed never reaches production. Recorded here so the
snapshot's one stale artifact is named rather than discovered.

## The loader extraction

`loader/index.html` (136,134 bytes, SHA-256
`55670b4faaded8965ae0f222f269e686be9e0ea738f597f1b734291dde477e0b`)
is the SanguineOS Cartridge Loader window standing alone:

- **Markup** — the window definition's HTML string from the desktop
  source, evaluated and embedded verbatim.
- **Styles** — the desktop's own rules, verbatim: the `:root` palette,
  `.win-body` typography, `.tool` / `.xp-btn` / `.statusline` / `.note`
  rules, and the full `CARTRIDGE LOADER` CSS block.
- **Script** — the desktop's lines for the cartridge core and loader,
  byte-for-byte (the core comment block through the end of
  `mountCartridge`), including the embedded cartridge core — verified
  byte-identical to `core/build/cartridge.wasm` above — and the
  `htBytes` helper the core loader uses. The extraction was asserted
  byte-identical against the desktop source by the extraction script,
  the page's script passes `node --check`, and a DOM smoke test
  (linkedom, network stubbed) ran the page's own code through mount,
  the offline view path, the full front-door poll to a held session,
  the no-character branch, and Lock — 9/9 checks.
- **Adaptations (the only ones)** — a page frame (a centered column
  and a border; CSS marked `ADAPTATION` in the file) in place of the
  desktop's window chrome, and one mount call handing `mountCartridge`
  the page's container element where the window manager handed it a
  window. The container carries the desktop's `win-body` class, so the
  loader renders in its own context. Behavior — flows, endpoints,
  network switch (`?cartnet=testnet`), session handling — is the
  desktop's, unchanged.

## Exclusions

- `house-worker/__pycache__/` — a Python bytecode cache, not source.
- **No file was excluded for containing a secret, because none did.**
  The source trees were scanned before copying for family-seed and
  `sEd…` shapes and for seed/secret values assigned in code: nothing.
  House seeds and the Xaman app credentials exist only as Worker
  secrets and mode-600 lab files outside the source repos
  (`set_secrets.py` and `deploy.py` read them in-process and print
  names and lengths only); the lab files were never part of the
  source tree and are not part of this package. The finished package
  was scanned again with the same patterns before its first commit:
  clean.

## Snapshot, not a fork

The Ledger Console is a snapshot of a living system. Development
continues in `blood-cartridge`, `bloodhook-defense`, and SanguineOS;
nothing here tracks them, and a future freeze would be a new dated
snapshot, not an edit of this one. The freeze record stands in the
Grimoire book as `strategy/LEDGER-CONSOLE-2026-12-26.md`.
