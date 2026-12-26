// Claim re-simulation: replay a Major Blood claim against the
// deterministic game core and print the run's true result.
//
// The house (house.py) derives the character config from the player's
// own trail and cross-checks the claim before calling this driver; the
// config applied here is the claim's, already verified equal to the
// derived one. The replay trusts nothing else in the claim: the seed
// and the step log are executed, and the result is read from the core.
//
// Usage: node claimcheck.mjs <claim.json> [game.wasm]
// Prints one JSON line: {score, waves_cleared, greens_docked,
// reds_killed, whales_killed}.
import fs from "node:fs";

const claim = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const wasmPath = process.argv[3] ||
  new URL("../../bloodhook-defense/dist/game.wasm", import.meta.url);
const wasmBytes = fs.readFileSync(wasmPath);
const { instance } = await WebAssembly.instantiate(wasmBytes, {});
const X = instance.exports;
const mem = X.memory;
if (X.__wasm_call_ctors) X.__wasm_call_ctors();

const ABILITY = { Bulwark: 1, Shadowstep: 2, Ember: 3, Mend: 4 };
const h = X.bh_open(BigInt(claim.seed));
const cfg = claim.config;
if (cfg) {
  X.bh_config(h, BigInt(cfg.STR), BigInt(cfg.DEX), BigInt(cfg.VIT),
    BigInt(cfg.INT), BigInt(cfg.WIS), BigInt(cfg.LUK), BigInt(cfg.level),
    ABILITY[cfg.ability] || 0);
}
for (const step of claim.steps) {
  if (step === "n") { X.bh_next(h); continue; }
  if (step === "d") { X.bh_dash(h); continue; }
  if (step === "r") { X.bh_retire(h); continue; }
  if (!Array.isArray(step)) throw new Error("bad step: " + JSON.stringify(step));
  if (step[0] === "b") X.bh_buy(h, step[1]);
  else if (step[0] === "d") X.bh_dash(h);
  else if (step[0] === "s") {
    X.bh_input(h, step[2], step[3], step[4]);
    X.bh_step(h, step[1]);
  } else throw new Error("bad step kind: " + step[0]);
}
const ptr = X.blood_alloc(15 * 4, 4);
const n = X.bh_result(h, ptr, 15);
const r = new Float32Array(mem.buffer, ptr, n);
const result = {
  score: Math.round(r[1]),
  waves_cleared: Math.round(r[3]),
  greens_docked: Math.round(r[4]),
  reds_killed: Math.round(r[5]),
  whales_killed: Math.round(r[6]),
};
console.log(JSON.stringify(result));
