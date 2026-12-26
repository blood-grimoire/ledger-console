"""Shared helpers for the BLOODCART/1 spike tooling.

Secrets discipline: the lab file holds throwaway testnet seeds and the
player's cartridge signature (a capability). This module reads it. Nothing
here prints a seed or the signature.
"""
import hashlib
import json
import os

from Crypto.Cipher import AES

LAB_PATH = os.path.expanduser("~/workspace/blood-deep-dive/cartridge-lab/lab.json")
MEMO_TYPE_HEX = "BLOODCART/1".encode("ascii").hex().upper()
FIXED_MESSAGE = b"BLOODCART-KEY v1"
ZERO_PREV = "0" * 64


def load_lab(path=None):
    with open(path or LAB_PATH) as f:
        return json.load(f)


def derive_key(signature_hex):
    """The cartridge key: SHA-256 of the 64 raw signature bytes."""
    return hashlib.sha256(bytes.fromhex(signature_hex)).digest()


def canonical(record):
    """Canonical bytes: fixed key order, compact JSON, UTF-8."""
    ordered = {
        "v": record["v"],
        "seq": record["seq"],
        "kind": record["kind"],
        "type": record["type"],
        "data": record["data"],
        "prev": record["prev"],
    }
    return json.dumps(ordered, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def chain_hash(record_bytes):
    return hashlib.sha256(record_bytes).hexdigest()


def encrypt(key, plaintext):
    """Envelope: nonce(12) || ciphertext || tag(16), AES-256-GCM."""
    nonce = os.urandom(12)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    ct, tag = cipher.encrypt_and_digest(plaintext)
    return nonce + ct + tag


def decrypt(key, envelope):
    nonce, rest = envelope[:12], envelope[12:]
    ct, tag = rest[:-16], rest[-16:]
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ct, tag)
