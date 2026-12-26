// Minimal XRPL support for the Blood Cartridge house Worker.
// Pure JS, WebCrypto for SHA-256/512 only. Implements exactly what the
// house needs: base58 (XRPL alphabet), RIPEMD-160 (for address
// derivation), Ed25519 sign/verify (BigInt, RFC 8032), the XRPL binary
// serialization for Payment transactions with memos, blob decoding for
// template verification, and JSON-RPC submission.
//
// Ed25519 accounts only. secp256k1 player accounts are refused with a
// stated reason (the format's sign-to-derive spike is Ed25519-proven;
// FORMAT.md section 9 lists secp256k1 as an open check).

export const hexToBytes = (h) => {
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(h.substr(i * 2, 2), 16);
  return out;
};
export const bytesToHex = (b) =>
  [...b].map((x) => x.toString(16).padStart(2, "0")).join("").toUpperCase();
export const concat = (...arrs) => {
  const n = arrs.reduce((a, x) => a + x.length, 0);
  const out = new Uint8Array(n);
  let o = 0;
  for (const a of arrs) { out.set(a, o); o += a.length; }
  return out;
};
export const ascii = (s) => new TextEncoder().encode(s);

export async function sha256(b) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", b));
}
export async function sha512(b) {
  return new Uint8Array(await crypto.subtle.digest("SHA-512", b));
}
export const sha512Half = async (b) => (await sha512(b)).slice(0, 32);

// ---------------- base58 (XRPL alphabet) ----------------
const ALPH = "rpshnaf39wBUDNEGHJKLM4PQRST7VWXYZ2bcdeCg65jkm8oFqi1tuvAxyz";
export function b58encode(bytes) {
  let n = 0n;
  for (const b of bytes) n = n * 256n + BigInt(b);
  let s = "";
  while (n > 0n) { s = ALPH[Number(n % 58n)] + s; n /= 58n; }
  for (const b of bytes) { if (b === 0) s = ALPH[0] + s; else break; }
  return s || ALPH[0];
}
export function b58decode(s) {
  let n = 0n;
  for (const c of s) {
    const v = ALPH.indexOf(c);
    if (v < 0) throw new Error("bad base58 char");
    n = n * 58n + BigInt(v);
  }
  let hex = n.toString(16);
  if (hex.length % 2) hex = "0" + hex;
  const body = n === 0n ? new Uint8Array(0) : hexToBytes(hex);
  let pad = 0;
  while (pad < s.length && s[pad] === ALPH[0]) pad++;
  return concat(new Uint8Array(pad), body);
}
function b58checkEncode(version, payload) {
  return (async () => {
    const body = concat(version, payload);
    const chk = (await sha256(await sha256(body))).slice(0, 4);
    return b58encode(concat(body, chk));
  })();
}
export function b58checkDecode(s) {
  const raw = b58decode(s);
  return raw.slice(0, raw.length - 4); // version || payload, checksum stripped
}

// ---------------- RIPEMD-160 (pure JS) ----------------
const RL = [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,7,4,13,1,10,6,15,3,12,0,9,5,2,14,11,8,3,10,14,4,9,15,8,1,2,7,0,6,13,11,5,12,1,9,11,10,0,8,12,4,13,3,7,15,14,5,6,2,4,0,5,9,7,12,2,10,14,1,3,8,11,6,15,13];
const RR = [5,14,7,0,9,2,11,4,13,6,15,8,1,10,3,12,6,11,3,7,0,13,5,10,14,15,8,12,4,9,1,2,15,5,1,3,7,14,6,9,11,8,12,2,10,0,4,13,8,6,4,1,3,11,15,0,5,12,2,13,9,7,10,14,12,15,10,4,1,5,8,7,6,2,13,14,0,3,9,11];
const SL = [11,14,15,12,5,8,7,9,11,13,14,15,6,7,9,8,7,6,8,13,11,9,7,15,7,12,15,9,11,7,13,12,11,13,6,7,14,9,13,15,14,8,13,6,5,12,7,5,11,12,14,15,14,15,9,8,9,14,5,6,8,6,5,12,9,15,5,11,6,8,13,12,5,12,13,14,11,8,5,6];
const SR = [8,9,9,11,13,15,15,5,7,7,8,11,14,14,12,6,9,13,15,7,12,8,9,11,7,7,12,7,6,15,13,11,9,7,15,11,8,6,6,14,12,13,5,14,13,13,7,5,15,5,8,11,14,14,6,14,6,9,12,9,12,5,15,8,8,5,12,9,12,5,14,6,8,13,6,5,15,13,11,11];
const KL = [0x00000000, 0x5a827999, 0x6ed9eba1, 0x8f1bbcdc, 0xa953fd4e];
const KR = [0x50a28be6, 0x5c4dd124, 0x6d703ef3, 0x7a6d76e9, 0x00000000];
const f = (j, x, y, z) => j < 16 ? x ^ y ^ z : j < 32 ? (x & y) | (~x & z) : j < 48 ? (x | ~y) ^ z : j < 64 ? (x & z) | (y & ~z) : x ^ (y | ~z);
const rol = (x, n) => ((x << n) | (x >>> (32 - n))) | 0;
export function ripemd160(msg) {
  const ml = msg.length;
  const total = (((ml + 8) >> 6) + 1) << 6;
  const buf = new Uint8Array(total);
  buf.set(msg);
  buf[ml] = 0x80;
  const dv = new DataView(buf.buffer);
  dv.setUint32(total - 8, (ml * 8) >>> 0, true);
  dv.setUint32(total - 4, Math.floor(ml / 0x20000000) >>> 0, true);
  let h0 = 0x67452301, h1 = 0xefcdab89, h2 = 0x98badcfe, h3 = 0x10325476, h4 = 0xc3d2e1f0;
  const X = new Int32Array(16);
  for (let off = 0; off < total; off += 64) {
    for (let i = 0; i < 16; i++) X[i] = dv.getInt32(off + i * 4, true);
    let al = h0, bl = h1, cl = h2, dl = h3, el = h4;
    let ar = h0, br = h1, cr = h2, dr = h3, er = h4;
    for (let j = 0; j < 80; j++) {
      let t = (rol((al + f(j, bl, cl, dl) + X[RL[j]] + KL[j >> 4]) | 0, SL[j]) + el) | 0;
      al = el; el = dl; dl = rol(cl, 10); cl = bl; bl = t;
      t = (rol((ar + f(79 - j, br, cr, dr) + X[RR[j]] + KR[j >> 4]) | 0, SR[j]) + er) | 0;
      ar = er; er = dr; dr = rol(cr, 10); cr = br; br = t;
    }
    const t = (h1 + cl + dr) | 0;
    h1 = (h2 + dl + er) | 0; h2 = (h3 + el + ar) | 0; h3 = (h4 + al + br) | 0;
    h4 = (h0 + bl + cr) | 0; h0 = t;
  }
  const out = new Uint8Array(20);
  const od = new DataView(out.buffer);
  [h0, h1, h2, h3, h4].forEach((h, i) => od.setUint32(i * 4, h >>> 0, true));
  return out;
}

// ---------------- Ed25519 (BigInt, RFC 8032) ----------------
const P = (1n << 255n) - 19n;
const L = (1n << 252n) + 27742317777372353535851937790883648493n;
const mod = (a) => ((a % P) + P) % P;
const modL = (a) => ((a % L) + L) % L;
const powmod = (a, e) => {
  let r = 1n, x = mod(a);
  while (e > 0n) { if (e & 1n) r = r * x % P; x = x * x % P; e >>= 1n; }
  return r;
};
const inv = (a) => powmod(a, P - 2n);
const D = mod(-121665n * inv(121666n));
const D2 = mod(2n * D);
const I = powmod(2n, (P - 1n) / 4n);
const Bx = mod(15112221349535400772501151409588531511454012693041857206046113283949847762202n);
const By = mod(46316835694926478169428394003475163141307993866256225615783033603165251855960n);
const B = [Bx, By, 1n, mod(Bx * By)];
const ID = [0n, 1n, 1n, 0n];
function ptAdd([X1, Y1, Z1, T1], [X2, Y2, Z2, T2]) {
  const A = mod((Y1 - X1) * (Y2 - X2)), Bv = mod((Y1 + X1) * (Y2 + X2));
  const C = mod(T1 * D2 * T2), Dv = mod(Z1 * 2n * Z2);
  const E = mod(Bv - A), F = mod(Dv - C), G = mod(Dv + C), H = mod(Bv + A);
  return [mod(E * F), mod(G * H), mod(F * G), mod(E * H)];
}
function ptDouble([X1, Y1, Z1]) {
  const A = mod(X1 * X1), Bv = mod(Y1 * Y1), C = mod(2n * Z1 * Z1), Dv = mod(-A);
  const E = mod((X1 + Y1) * (X1 + Y1) - A - Bv), G = mod(Dv + Bv), F = mod(G - C), H = mod(Dv - Bv);
  return [mod(E * F), mod(G * H), mod(F * G), mod(E * H)];
}
function ptMul(pt, n) {
  let r = ID, q = pt;
  while (n > 0n) { if (n & 1n) r = ptAdd(r, q); q = ptDouble(q); n >>= 1n; }
  return r;
}
function ptEncode([X, Y, Z]) {
  const zi = inv(Z), x = mod(X * zi), y = mod(Y * zi);
  const out = new Uint8Array(32);
  let v = y;
  for (let i = 0; i < 32; i++) { out[i] = Number(v & 0xffn); v >>= 8n; }
  if (x & 1n) out[31] |= 0x80;
  return out;
}
function ptDecode(b) {
  let y = 0n;
  for (let i = 31; i >= 0; i--) y = (y << 8n) | BigInt(b[i]);
  const sign = (b[31] & 0x80) ? 1n : 0n;
  y &= (1n << 255n) - 1n;
  if (y >= P) throw new Error("bad point y");
  const xx = mod((y * y - 1n) * inv(mod(D * y * y + 1n)));
  let x = powmod(xx, (P + 3n) / 8n);
  if (mod(x * x - xx) !== 0n) x = mod(x * I);
  if (mod(x * x - xx) !== 0n) throw new Error("point not on curve");
  if ((x & 1n) !== sign) x = mod(P - x);
  return [x, y, 1n, mod(x * y)];
}
const leToBig = (b) => { let v = 0n; for (let i = b.length - 1; i >= 0; i--) v = (v << 8n) | BigInt(b[i]); return v; };
const bigToLe = (v, n = 32) => { const o = new Uint8Array(n); for (let i = 0; i < n; i++) { o[i] = Number(v & 0xffn); v >>= 8n; } return o; };
async function clampScalar(h32) {
  const a = Uint8Array.from(h32.slice(0, 32));
  a[0] &= 248; a[31] &= 63; a[31] |= 64;
  return leToBig(a);
}
export async function ed25519PubFromSeed(seed32) {
  const h = await sha512(seed32);
  const a = await clampScalar(h);
  return ptEncode(ptMul(B, a));
}
export async function ed25519Sign(seed32, msg) {
  const h = await sha512(seed32);
  const a = await clampScalar(h);
  const prefix = h.slice(32);
  const A = ptEncode(ptMul(B, a));
  const r = modL(leToBig(await sha512(concat(prefix, msg))));
  const R = ptEncode(ptMul(B, r));
  const k = modL(leToBig(await sha512(concat(R, A, msg))));
  const S = modL(r + k * a);
  return concat(R, bigToLe(S));
}
export async function ed25519Verify(sig, msg, pub) {
  try {
    if (sig.length !== 64 || pub.length !== 32) return false;
    const A = ptDecode(pub);
    const Rbytes = sig.slice(0, 32);
    const R = ptDecode(Rbytes);
    const S = leToBig(sig.slice(32));
    if (S >= L) return false;
    const k = modL(leToBig(await sha512(concat(Rbytes, pub, msg))));
    const left = ptEncode(ptMul(B, S));
    const right = ptEncode(ptAdd(R, ptMul(A, k)));
    return bytesToHex(left) === bytesToHex(right);
  } catch { return false; }
}

// ---------------- XRPL keys / addresses ----------------
// An Ed25519 seed (sEd...) decodes to the 3-byte prefix 0x01E14B ||
// 16-byte entropy. Key derivation follows xrpl.js / xrpl-py exactly:
// the private scalar seed is SHA-512(entropy)[0:32], and that 32-byte
// value is then used as the RFC 8032 secret (hashed and clamped again
// inside the Ed25519 operations). Family seeds (0x21 || entropy) take
// the same Ed25519 path here; secp256k1 family seeds are not supported.
export async function keypairFromSeed(seedStr) {
  const raw = b58checkDecode(seedStr);
  let entropy;
  if (raw.length === 19 && raw[0] === 0x01 && raw[1] === 0xe1 && raw[2] === 0x4b) entropy = raw.slice(3);
  else if (raw.length === 17 && raw[0] === 0x21) entropy = raw.slice(1);
  else throw new Error("unsupported seed shape (Ed25519 seeds only)");
  const secret = (await sha512(entropy)).slice(0, 32);
  const pub = concat(new Uint8Array([0xed]), await ed25519PubFromSeed(secret));
  return { secret, pub, pubHex: bytesToHex(pub) };
}
export async function addressFromPub(pubBytes) {
  const accountId = ripemd160(await sha256(pubBytes));
  return b58checkEncode(new Uint8Array([0]), accountId);
}
export function accountIdFromAddress(addr) {
  const raw = b58checkDecode(addr);
  if (raw.length !== 21 || raw[0] !== 0) throw new Error("bad address");
  return raw.slice(1);
}

// ---------------- XRPL binary codec (subset) ----------------
// type codes (definitions.json): UInt16=1, UInt32=2, Hash256=5,
// Amount=6, Blob=7, AccountID=8, STObject=14, STArray=15
const FIELDS = {
  TransactionType: [1, 2], Flags: [2, 2], Sequence: [2, 4],
  LastLedgerSequence: [2, 27], Amount: [6, 1], Fee: [6, 8],
  SigningPubKey: [7, 3], TxnSignature: [7, 4],
  MemoType: [7, 12], MemoData: [7, 13], MemoFormat: [7, 14],
  Account: [8, 1], Destination: [8, 3], Memos: [15, 9], Memo: [14, 10],
};
const FIELD_BY_CODE = {};
for (const [name, [t, c]] of Object.entries(FIELDS)) FIELD_BY_CODE[t + ":" + c] = name;
function fieldHeader(t, c) {
  // When a code does not fit in the header nibble, the nibble is 0 and
  // the FULL code follows in the next byte (not code-16).
  const out = [];
  if (t < 16 && c < 16) out.push((t << 4) | c);
  else if (t < 16) out.push(t << 4, c);
  else if (c < 16) out.push(c, t);
  else out.push(0, t, c);
  return new Uint8Array(out);
}
function vlen(len) {
  if (len < 193) return new Uint8Array([len]);
  if (len <= 12480) { const v = len - 193; return new Uint8Array([193 + (v >> 8), v & 0xff]); }
  const v = len - 12481;
  return new Uint8Array([241 + (v >> 16), (v >> 8) & 0xff, v & 0xff]);
}
function amountBytes(dropsStr) {
  const v = BigInt(dropsStr);
  if (v < 0n || v >= (1n << 62n)) throw new Error("amount out of range");
  return bigEndianBytes((1n << 62n) | v, 8);
}
function bigEndianBytes(v, n) {
  const o = new Uint8Array(n);
  for (let i = n - 1; i >= 0; i--) { o[i] = Number(v & 0xffn); v >>= 8n; }
  return o;
}
function serializeValue(name, value) {
  const [t] = FIELDS[name];
  switch (t) {
    case 1: return bigEndianBytes(BigInt(value), 2);
    case 2: return bigEndianBytes(BigInt(value >>> 0), 4);
    case 6: return amountBytes(value);
    case 7: { const b = hexToBytes(value); return concat(vlen(b.length), b); }
    case 8: { const b = accountIdFromAddress(value); return concat(vlen(b.length), b); }
    case 14: return concat(serializeObject(value), new Uint8Array([0xe1]));
    case 15: {
      const parts = [];
      for (const item of value) {
        const [wrapper, obj] = Object.entries(item)[0];
        parts.push(fieldHeader(...FIELDS[wrapper]), serializeObject(obj), new Uint8Array([0xe1]));
      }
      return concat(...parts, new Uint8Array([0xf1]));
    }
  }
  throw new Error("cannot serialize " + name);
}
export function serializeObject(obj) {
  const entries = Object.entries(obj)
    .filter(([k]) => FIELDS[k])
    .sort((a, b) => {
      const [ta, ca] = FIELDS[a[0]], [tb, cb] = FIELDS[b[0]];
      return ta - tb || ca - cb;
    });
  const parts = [];
  for (const [k, v] of entries) parts.push(fieldHeader(...FIELDS[k]), serializeValue(k, v));
  return concat(...parts);
}
export async function signTx(tx, keypair) {
  const forSigning = { ...tx, SigningPubKey: keypair.pubHex };
  delete forSigning.TxnSignature;
  const signingData = concat(hexToBytes("53545800"), serializeObject(forSigning));
  // Ed25519 transaction signatures cover the RAW signing data (prefix +
  // serialization), not a hash of it — verified against a live testnet
  // node (tesSUCCESS) during the rehearsal build. (The SHA-512Half of
  // the signed blob, with the 0x54584E00 prefix, is the tx ID.)
  const sig = await ed25519Sign(keypair.secret, signingData);
  const signed = { ...forSigning, TxnSignature: bytesToHex(sig) };
  const blob = serializeObject(signed);
  const id = bytesToHex(await sha512Half(concat(hexToBytes("54584E00"), blob)));
  return { blob: bytesToHex(blob), id };
}
// Signing-hash bytes for verifying an already-signed blob's signature:
// re-serialize the decoded tx without TxnSignature, prefix 0x53545800.
export function signingDataFor(decodedTx) {
  const t = { ...decodedTx };
  delete t.TxnSignature;
  return concat(hexToBytes("53545800"), serializeObject(t));
}

// Decoder for the field subset above. Returns a plain object shaped like
// the encoder's input (amounts as drop strings, blobs as hex, accounts
// as classic addresses, TransactionType as its numeric value).
export function decodeTx(bytes) {
  let pos = 0;
  const readVlen = () => {
    const b1 = bytes[pos++];
    if (b1 < 193) return b1;
    if (b1 < 241) return 193 + ((b1 - 193) << 8) + bytes[pos++];
    return 12481 + ((b1 - 241) << 16) + (bytes[pos++] << 8) + bytes[pos++];
  };
  const readHeader = () => {
    const b1 = bytes[pos++];
    let t = b1 >> 4, c = b1 & 0x0f;
    if (t === 0) t = bytes[pos++];
    if (c === 0) c = bytes[pos++];
    return [t, c];
  };
  function readObject(inArray) {
    const obj = {};
    while (pos < bytes.length) {
      if (bytes[pos] === 0xe1) { pos++; return obj; }
      const [t, c] = readHeader();
      const name = FIELD_BY_CODE[t + ":" + c];
      if (!name) throw new Error("unknown field " + t + ":" + c);
      obj[name] = readValue(name, t);
    }
    if (inArray) throw new Error("unterminated object");
    return obj;
  }
  function readValue(name, t) {
    switch (t) {
      case 1: { const v = (bytes[pos] << 8) | bytes[pos + 1]; pos += 2; return v; }
      case 2: { const v = ((bytes[pos] << 24) | (bytes[pos + 1] << 16) | (bytes[pos + 2] << 8) | bytes[pos + 3]) >>> 0; pos += 4; return v; }
      case 6: {
        const hi = ((bytes[pos] & 0x3f) << 24) | (bytes[pos + 1] << 16) | (bytes[pos + 2] << 8) | bytes[pos + 3];
        const lo = ((bytes[pos + 4] << 24) | (bytes[pos + 5] << 16) | (bytes[pos + 6] << 8) | bytes[pos + 7]) >>> 0;
        pos += 8;
        return (BigInt(hi >>> 0) * 4294967296n + BigInt(lo)).toString();
      }
      case 7: { const n = readVlen(); const b = bytes.slice(pos, pos + n); pos += n; return bytesToHex(b); }
      case 8: { const n = readVlen(); const b = bytes.slice(pos, pos + n); pos += n; return b58encode(concat(new Uint8Array([0]), b, new Uint8Array(4))).length ? addressSync(b) : null; }
      case 14: return readObject(true);
      case 15: {
        const arr = [];
        while (bytes[pos] !== 0xf1) {
          const [t2, c2] = readHeader();
          const wname = FIELD_BY_CODE[t2 + ":" + c2];
          arr.push({ [wname]: readObject(true) });
        }
        pos++;
        return arr;
      }
    }
    throw new Error("cannot decode type " + t);
  }
  // address from a raw 20-byte account id needs a synchronous checksum;
  // ripemd/sha are sync here except the double-sha256 checksum, which we
  // compute with the sync fallback below.
  function addressSync(accountId) { return b58encodeSync(concat(new Uint8Array([0]), accountId)); }
  function b58encodeSync(body) {
    const chk = sha256Sync(sha256Sync(body)).slice(0, 4);
    return b58encode(concat(body, chk));
  }
  return readObject(false);
}

// Synchronous SHA-256 (needed only by the blob decoder's address
// checksum; small inputs, pure JS).
const K256 = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
export function sha256Sync(msg) {
  const total = (((msg.length + 8) >> 6) + 1) << 6;
  const buf = new Uint8Array(total);
  buf.set(msg); buf[msg.length] = 0x80;
  const dv = new DataView(buf.buffer);
  dv.setUint32(total - 4, (msg.length * 8) >>> 0);
  let h = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const w = new Int32Array(64);
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  for (let off = 0; off < total; off += 64) {
    for (let i = 0; i < 16; i++) w[i] = dv.getInt32(off + i * 4);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i-15],7) ^ rotr(w[i-15],18) ^ (w[i-15] >>> 3);
      const s1 = rotr(w[i-2],17) ^ rotr(w[i-2],19) ^ (w[i-2] >>> 10);
      w[i] = (w[i-16] + s0 + w[i-7] + s1) | 0;
    }
    let [a,b,c,d,e,ff,g,hh] = h;
    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
      const ch = (e & ff) ^ (~e & g);
      const t1 = (hh + S1 + ch + K256[i] + w[i]) | 0;
      const S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
      const mj = (a & b) ^ (a & c) ^ (b & c);
      const t2 = (S0 + mj) | 0;
      hh = g; g = ff; ff = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    h = h.map((x, i) => (x + [a,b,c,d,e,ff,g,hh][i]) | 0);
  }
  const out = new Uint8Array(32);
  const od = new DataView(out.buffer);
  h.forEach((x, i) => od.setUint32(i * 4, x >>> 0));
  return out;
}

// ---------------- JSON-RPC ----------------
export async function rpc(url, method, params) {
  let lastErr;
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const resp = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ method, params: [params] }),
      });
      const j = await resp.json();
      if (!j.result) throw new Error("RPC " + method + " failed");
      return j.result;
    } catch (e) {
      lastErr = e;
      await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
    }
  }
  throw lastErr;
}
