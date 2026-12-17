"""Cryptographic primitives: canonical JSON, SHA-256 commitments, blind-nullifier tickets, Merkle proofs, and Ed25519 signing."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from nacl.exceptions import BadSignatureError
from nacl.signing import SigningKey, VerifyKey

COMMIT_DOMAIN = "openfour-sealed-bid-v1"
NULLIFIER_DOMAIN = "openfour-eligibility-nullifier-v1"
MERKLE_LEAF_DOMAIN = "openfour-merkle-leaf-v1"
MERKLE_NODE_DOMAIN = "openfour-merkle-node-v1"
TICKET_DOMAIN = "openfour-eligibility-ticket-v1"


def canonical_json(obj: Any) -> str:
    """Serialize data into deterministic canonical JSON without whitespace."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(data: bytes | str) -> str:
    """Return lowercase hex SHA-256 digest."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def compute_bid_commitment(
    *,
    launch_id: str,
    bidder_ephemeral: str,
    amount_bnb_wei: int,
    max_price_wei: int,
    salt_hex: str,
) -> str:
    """Compute hiding + binding SHA-256 commitment over a sealed launch bid."""
    if amount_bnb_wei <= 0 or max_price_wei <= 0:
        raise ValueError("amount_bnb_wei and max_price_wei must be positive integers")
    if len(salt_hex.strip()) < 16:
        raise ValueError("salt_hex must be at least 16 hex characters")
    payload = {
        "domain": COMMIT_DOMAIN,
        "launch_id": launch_id,
        "bidder_ephemeral": bidder_ephemeral.lower(),
        "amount_bnb_wei": str(amount_bnb_wei),
        "max_price_wei": str(max_price_wei),
        "salt_hex": salt_hex.lower(),
    }
    return sha256_hex(canonical_json(payload))


def compute_nullifier(launch_id: str, holder_secret_hex: str) -> str:
    """Derive a per-launch unlinkable nullifier without exposing the underlying holder wallet."""
    if len(holder_secret_hex.strip()) < 16:
        raise ValueError("holder_secret_hex must be at least 16 characters")
    payload = {
        "domain": NULLIFIER_DOMAIN,
        "launch_id": launch_id,
        "holder_secret_hex": holder_secret_hex.lower(),
    }
    return sha256_hex(canonical_json(payload))


@dataclass(frozen=True)
class EligibilityTicket:
    """Signed selective-disclosure eligibility ticket bound to an ephemeral key and nullifier, never the main wallet."""

    launch_id: str
    tier: str
    bidder_ephemeral: str
    nullifier: str
    expires_block: int
    issuer_pubkey_hex: str
    signature_hex: str

    def body_dict(self) -> dict[str, Any]:
        return {
            "domain": TICKET_DOMAIN,
            "launch_id": self.launch_id,
            "tier": self.tier,
            "bidder_ephemeral": self.bidder_ephemeral.lower(),
            "nullifier": self.nullifier.lower(),
            "expires_block": self.expires_block,
        }

    def to_dict(self) -> dict[str, Any]:
        d = self.body_dict()
        d["issuer_pubkey_hex"] = self.issuer_pubkey_hex
        d["signature_hex"] = self.signature_hex
        return d


def generate_ed25519_keypair(seed_bytes: bytes | None = None) -> tuple[SigningKey, str]:
    """Generate or deterministically derive an Ed25519 signing key and hex verify key."""
    if seed_bytes is not None:
        if len(seed_bytes) != 32:
            raise ValueError("seed_bytes must be exactly 32 bytes")
        sk = SigningKey(seed_bytes)
    else:
        sk = SigningKey.generate()
    return sk, sk.verify_key.encode().hex()


def sign_payload(signing_key: SigningKey, payload: dict[str, Any]) -> str:
    """Sign canonical JSON payload with Ed25519 and return hex signature."""
    msg = canonical_json(payload).encode("utf-8")
    return signing_key.sign(msg).signature.hex()


def verify_payload_signature(pubkey_hex: str, payload: dict[str, Any], signature_hex: str) -> bool:
    """Verify Ed25519 signature over canonical JSON payload."""
    try:
        vk = VerifyKey(bytes.fromhex(pubkey_hex))
        sig = bytes.fromhex(signature_hex)
        vk.verify(canonical_json(payload).encode("utf-8"), sig)
        return True
    except (BadSignatureError, ValueError):
        return False


def issue_eligibility_ticket(
    *,
    issuer_key: SigningKey,
    launch_id: str,
    tier: str,
    bidder_ephemeral: str,
    nullifier: str,
    expires_block: int,
) -> EligibilityTicket:
    """Issue a selective-disclosure ticket bound only to ephemeral address + nullifier."""
    body = {
        "domain": TICKET_DOMAIN,
        "launch_id": launch_id,
        "tier": tier,
        "bidder_ephemeral": bidder_ephemeral.lower(),
        "nullifier": nullifier.lower(),
        "expires_block": expires_block,
    }
    sig_hex = sign_payload(issuer_key, body)
    return EligibilityTicket(
        launch_id=launch_id,
        tier=tier,
        bidder_ephemeral=bidder_ephemeral.lower(),
        nullifier=nullifier.lower(),
        expires_block=expires_block,
        issuer_pubkey_hex=issuer_key.verify_key.encode().hex(),
        signature_hex=sig_hex,
    )


def verify_eligibility_ticket(ticket: EligibilityTicket, expected_issuer_pubkey_hex: str, current_block: int) -> bool:
    """Verify issuer Ed25519 signature and block expiry on an eligibility ticket."""
    if ticket.issuer_pubkey_hex.lower() != expected_issuer_pubkey_hex.lower():
        return False
    if current_block > ticket.expires_block:
        return False
    return verify_payload_signature(expected_issuer_pubkey_hex, ticket.body_dict(), ticket.signature_hex)


def hash_merkle_leaf(leaf_payload: dict[str, Any]) -> str:
    """Domain-separated SHA-256 hash of a canonical allocation leaf."""
    return sha256_hex(f"{MERKLE_LEAF_DOMAIN}:{canonical_json(leaf_payload)}")


def _hash_pair(left_hex: str, right_hex: str) -> str:
    return sha256_hex(f"{MERKLE_NODE_DOMAIN}:{left_hex}:{right_hex}")


def build_merkle_tree(leaves: list[dict[str, Any]]) -> tuple[str, list[list[dict[str, str]]]]:
    """Build deterministic binary SHA-256 Merkle tree and return (root_hex, per_leaf_proofs)."""
    if not leaves:
        empty_root = sha256_hex(f"{MERKLE_NODE_DOMAIN}:EMPTY")
        return empty_root, []

    leaf_hashes = [hash_merkle_leaf(item) for item in leaves]
    levels: list[list[str]] = [leaf_hashes]

    cur = leaf_hashes
    while len(cur) > 1:
        nxt: list[str] = []
        for i in range(0, len(cur), 2):
            left = cur[i]
            right = cur[i + 1] if i + 1 < len(cur) else cur[i]
            nxt.append(_hash_pair(left, right))
        levels.append(nxt)
        cur = nxt

    root = cur[0]
    proofs: list[list[dict[str, str]]] = []
    for idx in range(len(leaf_hashes)):
        proof: list[dict[str, str]] = []
        pos = idx
        for level in levels[:-1]:
            if pos % 2 == 0:
                sib_idx = pos + 1 if pos + 1 < len(level) else pos
                proof.append({"position": "right", "hash": level[sib_idx]})
            else:
                proof.append({"position": "left", "hash": level[pos - 1]})
            pos //= 2
        proofs.append(proof)
    return root, proofs


def verify_merkle_proof(leaf_payload: dict[str, Any], proof: list[dict[str, str]], expected_root: str) -> bool:
    """Verify a leaf's inclusion proof against an expected SHA-256 Merkle root."""
    cur = hash_merkle_leaf(leaf_payload)
    for step in proof:
        pos = step.get("position")
        sib = step.get("hash", "")
        if pos == "right":
            cur = _hash_pair(cur, sib)
        elif pos == "left":
            cur = _hash_pair(sib, cur)
        else:
            return False
    return cur.lower() == expected_root.lower()
