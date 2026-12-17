"""Offline unit tests for SealedLaunchSession anti-sniper invariants & verification."""

from __future__ import annotations

import copy
import pytest

from openfour_sealed_launch.bsc_anchor import offline_synthetic_anchor
from openfour_sealed_launch.crypto import compute_bid_commitment, generate_ed25519_keypair
from openfour_sealed_launch.engine import SealedLaunchSession, run_demo_simulation, verify_settlement_receipt
from openfour_sealed_launch.openfour_adapter import OpenFourLaunchConfig


def _make_config(max_wallet_bps: int = 2000, token_gated: bool = True) -> OpenFourLaunchConfig:
    return OpenFourLaunchConfig(
        launch_id="test-launch-01",
        token_name="TestMeme",
        token_symbol="TMEME",
        total_supply_tokens=1_000_000,
        launch_supply_tokens=100_000,
        reserve_price_wei_per_token=100,
        max_wallet_bps=max_wallet_bps,
        commit_window_blocks=50,
        reveal_window_blocks=50,
        token_gated=token_gated,
    )


def test_anti_sniper_arrival_order_invariance() -> None:
    """Submitting identical bids in reversed block arrival order must yield identical allocations & Merkle root."""
    issuer_sk, _ = generate_ed25519_keypair(b"1" * 32)
    auditor_sk, _ = generate_ed25519_keypair(b"2" * 32)
    cfg = _make_config(max_wallet_bps=2000, token_gated=True)

    bids = [
        ("ephem_1", "holder_secret_000001", 10_000_000, 200, "salt_0000000000000001"),
        ("ephem_2", "holder_secret_000002", 10_000_000, 150, "salt_0000000000000002"),
        ("ephem_3", "holder_secret_000003", 10_000_000, 180, "salt_0000000000000003"),
        ("ephem_4", "holder_secret_000004", 10_000_000, 120, "salt_0000000000000004"),
    ]

    def run_order(ordered_bids: list[tuple[str, str, int, int, str]]) -> dict:
        sess = SealedLaunchSession(cfg, start_block=1000, issuer_key=issuer_sk, auditor_key=auditor_sk)
        commits = []
        for idx, (eph, sec, amt, price, salt) in enumerate(ordered_bids):
            t = sess.issue_ticket_for_holder(holder_secret_hex=sec, bidder_ephemeral=eph)
            ch = compute_bid_commitment(
                launch_id=cfg.launch_id,
                bidder_ephemeral=eph,
                amount_bnb_wei=amt,
                max_price_wei=price,
                salt_hex=salt,
            )
            sess.submit_commitment(
                commitment_hash=ch,
                bidder_ephemeral=eph,
                nullifier=t.nullifier,
                commit_block=1001 + idx,
                ticket=t,
            )
            commits.append((ch, eph, amt, price, salt))
        for idx, (ch, eph, amt, price, salt) in enumerate(commits):
            sess.reveal_bid(
                commitment_hash=ch,
                bidder_ephemeral=eph,
                amount_bnb_wei=amt,
                max_price_wei=price,
                salt_hex=salt,
                reveal_block=1051 + idx,
            )
        return sess.settle(anchor=offline_synthetic_anchor())

    r_forward = run_order(bids)
    r_reverse = run_order(list(reversed(bids)))

    assert r_forward["settlement_body"]["merkle_root"] == r_reverse["settlement_body"]["merkle_root"]
    assert r_forward["settlement_body"]["uniform_clearing_price_wei"] == r_reverse["settlement_body"]["uniform_clearing_price_wei"]
    assert [a["leaf"] for a in r_forward["allocations"]] == [a["leaf"] for a in r_reverse["allocations"]]


def test_nullifier_replay_and_preimage_tamper_rejected() -> None:
    issuer_sk, _ = generate_ed25519_keypair(b"3" * 32)
    sess = SealedLaunchSession(_make_config(), start_block=2000, issuer_key=issuer_sk)
    ticket = sess.issue_ticket_for_holder(holder_secret_hex="holder_secret_replay_1", bidder_ephemeral="ephem_a")
    ch = compute_bid_commitment(
        launch_id="test-launch-01",
        bidder_ephemeral="ephem_a",
        amount_bnb_wei=5000,
        max_price_wei=120,
        salt_hex="salt_1234567890abcdef",
    )
    sess.submit_commitment(
        commitment_hash=ch,
        bidder_ephemeral="ephem_a",
        nullifier=ticket.nullifier,
        commit_block=2010,
        ticket=ticket,
    )

    # Replay with different commitment & ephemeral but same nullifier must fail
    ticket2 = sess.issue_ticket_for_holder(holder_secret_hex="holder_secret_replay_1", bidder_ephemeral="ephem_b")
    ch2 = compute_bid_commitment(
        launch_id="test-launch-01",
        bidder_ephemeral="ephem_b",
        amount_bnb_wei=5000,
        max_price_wei=120,
        salt_hex="salt_fedcba0987654321",
    )
    with pytest.raises(ValueError, match="nullifier already used"):
        sess.submit_commitment(
            commitment_hash=ch2,
            bidder_ephemeral="ephem_b",
            nullifier=ticket2.nullifier,
            commit_block=2012,
            ticket=ticket2,
        )

    # Tampered amount on reveal must fail
    with pytest.raises(ValueError, match="commitment hash mismatch"):
        sess.reveal_bid(
            commitment_hash=ch,
            bidder_ephemeral="ephem_a",
            amount_bnb_wei=9999,
            max_price_wei=120,
            salt_hex="salt_1234567890abcdef",
            reveal_block=2060,
        )


def test_demo_simulation_and_receipt_tamper_detection() -> None:
    receipt = run_demo_simulation(anchor=offline_synthetic_anchor())
    ver = verify_settlement_receipt(receipt)
    assert ver["passed"] is True
    assert ver["signature_valid"] is True
    assert ver["revealed_commitments_verified"] == 6
    assert ver["merkle_proofs_verified"] == 6

    # Verify public_commitments leak ZERO bid amounts or max prices
    for pc in receipt["public_commitments"]:
        assert "amount_bnb_wei" not in pc
        assert "max_price_wei" not in pc

    # Tampering with allocation leaf fails verification
    bad = copy.deepcopy(receipt)
    bad["allocations"][0]["leaf"]["allocated_tokens"] += 1
    ver_bad = verify_settlement_receipt(bad)
    assert ver_bad["passed"] is False
    assert any("merkle proof" in v for v in ver_bad["violations"])
