"""Core Sealed-Commitment Fair Launch & Anti-Sniper Settlement Engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from nacl.signing import SigningKey

from .crypto import (
    EligibilityTicket,
    build_merkle_tree,
    compute_bid_commitment,
    compute_nullifier,
    generate_ed25519_keypair,
    issue_eligibility_ticket,
    sha256_hex,
    sign_payload,
    verify_eligibility_ticket,
    verify_merkle_proof,
    verify_payload_signature,
)
from .openfour_adapter import OpenFourLaunchConfig, export_openfour_manifest


@dataclass(frozen=True)
class PublicCommitmentRecord:
    """Publicly posted sealed commitment — leaks zero bid amount or max price."""

    commitment_hash: str
    bidder_ephemeral: str
    nullifier: str
    commit_block: int
    tier: str


@dataclass(frozen=True)
class RevealedBid:
    """Verified plaintext bid revealed during the reveal window."""

    commitment_hash: str
    bidder_ephemeral: str
    nullifier: str
    amount_bnb_wei: int
    max_price_wei: int
    salt_hex: str
    commit_block: int
    tier: str


class SealedLaunchSession:
    """Manages commit, reveal, anti-sniper order-invariant uniform clearing, and Merkle proof issuance."""

    def __init__(
        self,
        config: OpenFourLaunchConfig,
        *,
        start_block: int,
        issuer_key: SigningKey | None = None,
        auditor_key: SigningKey | None = None,
    ) -> None:
        config.validate()
        self.config = config
        self.start_block = start_block
        self.commit_end_block = start_block + config.commit_window_blocks
        self.reveal_end_block = self.commit_end_block + config.reveal_window_blocks

        if issuer_key is None:
            issuer_key, _ = generate_ed25519_keypair()
        if auditor_key is None:
            auditor_key, _ = generate_ed25519_keypair()

        self.issuer_key = issuer_key
        self.issuer_pubkey_hex = issuer_key.verify_key.encode().hex()
        self.auditor_key = auditor_key
        self.auditor_pubkey_hex = auditor_key.verify_key.encode().hex()

        self.commitments: dict[str, PublicCommitmentRecord] = {}
        self.used_nullifiers: set[str] = set()
        self.revealed_bids: dict[str, RevealedBid] = {}

    def issue_ticket_for_holder(
        self,
        *,
        holder_secret_hex: str,
        bidder_ephemeral: str,
        tier: str = "MEME_OG",
    ) -> EligibilityTicket:
        """Issue an unlinkable eligibility ticket; holder_secret_hex never touches the public launch log."""
        nullifier = compute_nullifier(self.config.launch_id, holder_secret_hex)
        return issue_eligibility_ticket(
            issuer_key=self.issuer_key,
            launch_id=self.config.launch_id,
            tier=tier,
            bidder_ephemeral=bidder_ephemeral,
            nullifier=nullifier,
            expires_block=self.commit_end_block,
        )

    def submit_commitment(
        self,
        *,
        commitment_hash: str,
        bidder_ephemeral: str,
        nullifier: str,
        commit_block: int,
        ticket: EligibilityTicket | None = None,
    ) -> PublicCommitmentRecord:
        """Accept a sealed SHA-256 commitment within the commit window (anti-replay via nullifier)."""
        if not (self.start_block <= commit_block <= self.commit_end_block):
            raise ValueError(f"commit_block {commit_block} outside commit window [{self.start_block}, {self.commit_end_block}]")
        norm_commit = commitment_hash.lower()
        norm_ephem = bidder_ephemeral.lower()
        norm_null = nullifier.lower()

        if norm_commit in self.commitments:
            raise ValueError("duplicate commitment_hash")
        if norm_null in self.used_nullifiers:
            raise ValueError("nullifier already used in this launch")

        tier = "PUBLIC"
        if self.config.token_gated:
            if ticket is None:
                raise ValueError("token-gated launch requires an EligibilityTicket")
            if ticket.launch_id != self.config.launch_id:
                raise ValueError("ticket launch_id mismatch")
            if ticket.bidder_ephemeral.lower() != norm_ephem or ticket.nullifier.lower() != norm_null:
                raise ValueError("ticket binding mismatch with bidder_ephemeral or nullifier")
            if not verify_eligibility_ticket(ticket, self.issuer_pubkey_hex, commit_block):
                raise ValueError("invalid or expired EligibilityTicket signature")
            tier = ticket.tier

        rec = PublicCommitmentRecord(
            commitment_hash=norm_commit,
            bidder_ephemeral=norm_ephem,
            nullifier=norm_null,
            commit_block=commit_block,
            tier=tier,
        )
        self.commitments[norm_commit] = rec
        self.used_nullifiers.add(norm_null)
        return rec

    def reveal_bid(
        self,
        *,
        commitment_hash: str,
        bidder_ephemeral: str,
        amount_bnb_wei: int,
        max_price_wei: int,
        salt_hex: str,
        reveal_block: int,
    ) -> RevealedBid:
        """Reveal a previously committed bid and verify SHA-256 binding."""
        if not (self.commit_end_block < reveal_block <= self.reveal_end_block):
            raise ValueError(
                f"reveal_block {reveal_block} outside reveal window ({self.commit_end_block}, {self.reveal_end_block}]"
            )
        norm_commit = commitment_hash.lower()
        rec = self.commitments.get(norm_commit)
        if rec is None:
            raise ValueError("unknown commitment_hash")
        if norm_commit in self.revealed_bids:
            raise ValueError("commitment already revealed")
        if rec.bidder_ephemeral != bidder_ephemeral.lower():
            raise ValueError("bidder_ephemeral does not match commitment record")

        expected = compute_bid_commitment(
            launch_id=self.config.launch_id,
            bidder_ephemeral=bidder_ephemeral,
            amount_bnb_wei=amount_bnb_wei,
            max_price_wei=max_price_wei,
            salt_hex=salt_hex,
        )
        if expected.lower() != norm_commit:
            raise ValueError("commitment hash mismatch on reveal")

        rev = RevealedBid(
            commitment_hash=norm_commit,
            bidder_ephemeral=rec.bidder_ephemeral,
            nullifier=rec.nullifier,
            amount_bnb_wei=amount_bnb_wei,
            max_price_wei=max_price_wei,
            salt_hex=salt_hex.lower(),
            commit_block=rec.commit_block,
            tier=rec.tier,
        )
        self.revealed_bids[norm_commit] = rev
        return rev

    def settle(self, *, anchor: dict[str, Any]) -> dict[str, Any]:
        """Run deterministic, arrival-order-invariant uniform clearing and emit signed Merkle receipts."""
        eligible = [
            b for b in self.revealed_bids.values() if b.max_price_wei >= self.config.reserve_price_wei_per_token
        ]
        # Order-invariant sorting: highest willingness-to-pay first, then commitment_hash tie-breaker.
        # Arrival block / commit submission order NEVER influences priority -> neutralizes mempool snipers!
        eligible.sort(key=lambda b: (-b.max_price_wei, b.commitment_hash))

        max_tokens_per_wallet = (self.config.launch_supply_tokens * self.config.max_wallet_bps) // 10_000
        if max_tokens_per_wallet <= 0:
            max_tokens_per_wallet = 1

        # Determine uniform clearing price and capped token demand at each candidate price level
        # Step 1: iterate descending prices; at candidate price p, every bid with max_price >= p demands
        # floor(amount_bnb_wei / p) capped by max_tokens_per_wallet.
        if not eligible:
            clearing_price = self.config.reserve_price_wei_per_token
            allocations_raw: list[dict[str, Any]] = []
        else:
            distinct_prices = sorted({b.max_price_wei for b in eligible}, reverse=True)
            chosen_price = distinct_prices[0]
            for p in distinct_prices:
                total_demand = sum(
                    min(b.amount_bnb_wei // p, max_tokens_per_wallet) for b in eligible if b.max_price_wei >= p
                )
                chosen_price = p
                if total_demand >= self.config.launch_supply_tokens:
                    break
            clearing_price = chosen_price

            winners = [b for b in eligible if b.max_price_wei >= clearing_price]
            raw_demands = [min(b.amount_bnb_wei // clearing_price, max_tokens_per_wallet) for b in winners]
            total_demand = sum(raw_demands)

            allocations_raw = []
            for b, dem in zip(winners, raw_demands):
                if total_demand <= self.config.launch_supply_tokens or total_demand == 0:
                    alloc_tokens = dem
                else:
                    # Deterministic pro-rata scaling when oversubscribed at uniform clearing price
                    alloc_tokens = (dem * self.config.launch_supply_tokens) // total_demand
                cost_wei = alloc_tokens * clearing_price
                refund_wei = b.amount_bnb_wei - cost_wei
                allocations_raw.append(
                    {
                        "bidder_ephemeral": b.bidder_ephemeral,
                        "nullifier": b.nullifier,
                        "commitment_hash": b.commitment_hash,
                        "tier": b.tier,
                        "allocated_tokens": alloc_tokens,
                        "clearing_price_wei": clearing_price,
                        "paid_bnb_wei": cost_wei,
                        "refund_bnb_wei": refund_wei,
                    }
                )

        # Include unallocated/below-reserve revealed bids with 0 allocation for complete auditability
        winner_commits = {a["commitment_hash"] for a in allocations_raw}
        for b in sorted(self.revealed_bids.values(), key=lambda x: x.commitment_hash):
            if b.commitment_hash not in winner_commits:
                allocations_raw.append(
                    {
                        "bidder_ephemeral": b.bidder_ephemeral,
                        "nullifier": b.nullifier,
                        "commitment_hash": b.commitment_hash,
                        "tier": b.tier,
                        "allocated_tokens": 0,
                        "clearing_price_wei": clearing_price,
                        "paid_bnb_wei": 0,
                        "refund_bnb_wei": b.amount_bnb_wei,
                    }
                )

        allocations_raw.sort(key=lambda a: a["commitment_hash"])
        merkle_root, proofs = build_merkle_tree(allocations_raw)

        public_commits = [
            {
                "commitment_hash": c.commitment_hash,
                "bidder_ephemeral": c.bidder_ephemeral,
                "nullifier": c.nullifier,
                "commit_block": c.commit_block,
                "tier": c.tier,
            }
            for c in sorted(self.commitments.values(), key=lambda x: x.commitment_hash)
        ]

        revealed_records = [
            {
                "commitment_hash": b.commitment_hash,
                "bidder_ephemeral": b.bidder_ephemeral,
                "nullifier": b.nullifier,
                "amount_bnb_wei": str(b.amount_bnb_wei),
                "max_price_wei": str(b.max_price_wei),
                "salt_hex": b.salt_hex,
                "commit_block": b.commit_block,
                "tier": b.tier,
            }
            for b in sorted(self.revealed_bids.values(), key=lambda x: x.commitment_hash)
        ]

        total_allocated_tokens = sum(a["allocated_tokens"] for a in allocations_raw)
        total_raised_bnb_wei = sum(a["paid_bnb_wei"] for a in allocations_raw)

        settlement_body = {
            "schema": "openfour.sealed-launch.receipt.v1",
            "simulation_mode": "SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS",
            "launch_id": self.config.launch_id,
            "token_symbol": self.config.token_symbol,
            "start_block": self.start_block,
            "commit_end_block": self.commit_end_block,
            "reveal_end_block": self.reveal_end_block,
            "total_commitments": len(public_commits),
            "total_revealed": len(revealed_records),
            "unrevealed_count": len(public_commits) - len(revealed_records),
            "uniform_clearing_price_wei": str(clearing_price),
            "max_tokens_per_wallet": max_tokens_per_wallet,
            "total_allocated_tokens": total_allocated_tokens,
            "total_raised_bnb_wei": str(total_raised_bnb_wei),
            "merkle_root": merkle_root,
            "bsc_anchor": anchor,
            "auditor_pubkey_hex": self.auditor_pubkey_hex,
            "issuer_pubkey_hex": self.issuer_pubkey_hex,
        }

        settlement_sha256 = sha256_hex(
            f"{settlement_body['launch_id']}:{settlement_body['merkle_root']}:{settlement_body['total_raised_bnb_wei']}"
        )
        # Canonical full-body SHA-256 + Ed25519 signature
        from .crypto import canonical_json

        manifest_sha256 = sha256_hex(canonical_json(settlement_body))
        signature_hex = sign_payload(self.auditor_key, settlement_body)

        allocations_with_proofs = [
            {
                "leaf": leaf,
                "merkle_proof": proof,
            }
            for leaf, proof in zip(allocations_raw, proofs)
        ]

        openfour_manifest = export_openfour_manifest(
            self.config,
            anchor=anchor,
            merkle_root=merkle_root,
            auditor_pubkey_hex=self.auditor_pubkey_hex,
        )

        return {
            "settlement_body": settlement_body,
            "manifest_sha256": manifest_sha256,
            "summary_tag_sha256": settlement_sha256,
            "auditor_signature_hex": signature_hex,
            "public_commitments": public_commits,
            "revealed_bids": revealed_records,
            "allocations": allocations_with_proofs,
            "openfour_manifest": openfour_manifest,
        }


def verify_settlement_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    """Independently verify Ed25519 signature, SHA-256 commitments, anti-whale caps, and all Merkle proofs."""
    violations: list[str] = []
    body = receipt.get("settlement_body", {})
    pubkey = str(body.get("auditor_pubkey_hex") or "")
    sig = str(receipt.get("auditor_signature_hex") or "")

    from .crypto import canonical_json

    expected_sha = sha256_hex(canonical_json(body))
    if receipt.get("manifest_sha256") != expected_sha:
        violations.append("manifest_sha256 mismatch")

    sig_ok = verify_payload_signature(pubkey, body, sig)
    if not sig_ok:
        violations.append("invalid Ed25519 auditor signature")

    launch_id = str(body.get("launch_id") or "")
    commitments_by_hash = {
        c["commitment_hash"]: c for c in receipt.get("public_commitments", []) if isinstance(c, dict)
    }

    # Verify nullifier uniqueness across public commitments
    seen_nullifiers: set[str] = set()
    for c in commitments_by_hash.values():
        n = str(c.get("nullifier") or "")
        if n in seen_nullifiers:
            violations.append(f"duplicate nullifier {n}")
        seen_nullifiers.add(n)

    # Verify every revealed bid matches its sealed SHA-256 commitment
    revealed_ok = 0
    for rev in receipt.get("revealed_bids", []):
        ch = str(rev.get("commitment_hash") or "")
        if ch not in commitments_by_hash:
            violations.append(f"revealed bid {ch} missing from public_commitments")
            continue
        recomputed = compute_bid_commitment(
            launch_id=launch_id,
            bidder_ephemeral=str(rev["bidder_ephemeral"]),
            amount_bnb_wei=int(rev["amount_bnb_wei"]),
            max_price_wei=int(rev["max_price_wei"]),
            salt_hex=str(rev["salt_hex"]),
        )
        if recomputed != ch:
            violations.append(f"commitment preimage mismatch for {ch}")
        else:
            revealed_ok += 1

    # Verify Merkle inclusion proof & anti-whale wallet cap for every allocation leaf
    merkle_root = str(body.get("merkle_root") or "")
    max_wallet_cap = int(body.get("max_tokens_per_wallet") or 0)
    proofs_ok = 0
    for entry in receipt.get("allocations", []):
        leaf = entry.get("leaf", {})
        proof = entry.get("merkle_proof", [])
        if not verify_merkle_proof(leaf, proof, merkle_root):
            violations.append(f"invalid merkle proof for {leaf.get('commitment_hash')}")
        else:
            proofs_ok += 1
        if max_wallet_cap > 0 and int(leaf.get("allocated_tokens", 0)) > max_wallet_cap:
            violations.append(f"wallet cap exceeded for {leaf.get('commitment_hash')}")

    return {
        "passed": len(violations) == 0,
        "signature_valid": sig_ok,
        "revealed_commitments_verified": revealed_ok,
        "merkle_proofs_verified": proofs_ok,
        "violations": violations,
    }


def run_demo_simulation(
    *,
    anchor: dict[str, Any],
    seed_hex: str = "4f70656e466f75725365616c65644c61756e636844656d6f5365656432303236",
) -> dict[str, Any]:
    """Run a reproducible 6-participant synthetic fair meme launch simulation (including sniper attempt)."""
    seed_bytes = bytes.fromhex(seed_hex)
    issuer_sk, _ = generate_ed25519_keypair(seed_bytes)
    auditor_sk, _ = generate_ed25519_keypair(bytes.fromhex(sha256_hex(seed_bytes + b":auditor")))

    cfg = OpenFourLaunchConfig(
        launch_id="openfour-pepe-bnb-sim-001",
        token_name="CipherFrog BNB (Simulated)",
        token_symbol="CFROG",
        total_supply_tokens=1_000_000_000,
        launch_supply_tokens=100_000_000,
        reserve_price_wei_per_token=100_000_000_000,  # 1e-7 BNB per token
        max_wallet_bps=2000,  # 20% cap -> 20,000,000 CFROG max per participant
        commit_window_blocks=100,
        reveal_window_blocks=50,
        token_gated=True,
    )
    start_blk = int(anchor.get("block_number") or 46_000_000)
    session = SealedLaunchSession(cfg, start_block=start_blk, issuer_key=issuer_sk, auditor_key=auditor_sk)

    # Synthetic participants (0 real keys / 0 mainnet funds):
    # Note how bidder 5 ("mempool_sniper_late_low") commits early vs bidder 2 committing later with higher price,
    # proving commit arrival block does NOT affect clearing priority.
    synthetic_bidders = [
        ("ephem_0x11a1", "holder_secret_alpha_0001", "OG_PASS", 3_000_000_000_000_000_000, 150_000_000_000, "salt_a1b2c3d4e5f60001", 5),
        ("ephem_0x22b2", "holder_secret_bravo_0002", "OG_PASS", 5_000_000_000_000_000_000, 180_000_000_000, "salt_a1b2c3d4e5f60002", 42),
        ("ephem_0x33c3", "holder_secret_charlie_0003", "MEME_CLUB", 2_500_000_000_000_000_000, 140_000_000_000, "salt_a1b2c3d4e5f60003", 18),
        ("ephem_0x44d4", "holder_secret_delta_0004", "MEME_CLUB", 4_000_000_000_000_000_000, 160_000_000_000, "salt_a1b2c3d4e5f60004", 77),
        ("ephem_0x55e5", "holder_secret_echo_0005", "PUBLIC_TIER", 6_000_000_000_000_000_000, 140_000_000_000, "salt_a1b2c3d4e5f60005", 1),
        ("ephem_0x66f6", "holder_secret_foxtrot_0006", "PUBLIC_TIER", 1_500_000_000_000_000_000, 90_000_000_000, "salt_a1b2c3d4e5f60006", 2),
    ]

    committed: list[tuple[str, str, int, int, str]] = []
    for ephem, h_sec, tier, amt_wei, max_p_wei, salt, blk_offset in synthetic_bidders:
        ticket = session.issue_ticket_for_holder(
            holder_secret_hex=h_sec,
            bidder_ephemeral=ephem,
            tier=tier,
        )
        ch = compute_bid_commitment(
            launch_id=cfg.launch_id,
            bidder_ephemeral=ephem,
            amount_bnb_wei=amt_wei,
            max_price_wei=max_p_wei,
            salt_hex=salt,
        )
        session.submit_commitment(
            commitment_hash=ch,
            bidder_ephemeral=ephem,
            nullifier=ticket.nullifier,
            commit_block=start_blk + blk_offset,
            ticket=ticket,
        )
        committed.append((ch, ephem, amt_wei, max_p_wei, salt))

    for idx, (ch, ephem, amt_wei, max_p_wei, salt) in enumerate(committed):
        session.reveal_bid(
            commitment_hash=ch,
            bidder_ephemeral=ephem,
            amount_bnb_wei=amt_wei,
            max_price_wei=max_p_wei,
            salt_hex=salt,
            reveal_block=session.commit_end_block + 1 + idx,
        )

    return session.settle(anchor=anchor)
