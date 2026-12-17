"""Offline unit tests for openfour_sealed_launch.crypto."""

from __future__ import annotations

import pytest

from openfour_sealed_launch.crypto import (
    build_merkle_tree,
    compute_bid_commitment,
    compute_nullifier,
    generate_ed25519_keypair,
    issue_eligibility_ticket,
    verify_eligibility_ticket,
    verify_merkle_proof,
    verify_payload_signature,
)


def test_bid_commitment_hiding_and_binding() -> None:
    c1 = compute_bid_commitment(
        launch_id="sim-1",
        bidder_ephemeral="ephem_0xabc",
        amount_bnb_wei=1_000_000_000_000_000_000,
        max_price_wei=150_000_000_000,
        salt_hex="deadbeefcafebabe1234",
    )
    c2 = compute_bid_commitment(
        launch_id="sim-1",
        bidder_ephemeral="ephem_0xabc",
        amount_bnb_wei=1_000_000_000_000_000_000,
        max_price_wei=150_000_000_000,
        salt_hex="deadbeefcafebabe9999",
    )
    assert c1 != c2
    assert len(c1) == 64

    with pytest.raises(ValueError):
        compute_bid_commitment(
            launch_id="sim-1",
            bidder_ephemeral="ephem_0xabc",
            amount_bnb_wei=0,
            max_price_wei=100,
            salt_hex="deadbeefcafebabe1234",
        )


def test_nullifier_and_eligibility_ticket_lifecycle() -> None:
    sk, pk = generate_ed25519_keypair(b"a" * 32)
    nullifier = compute_nullifier("launch-x", "secret_holder_key_0001")
    assert nullifier == compute_nullifier("launch-x", "secret_holder_key_0001")
    assert nullifier != compute_nullifier("launch-y", "secret_holder_key_0001")

    ticket = issue_eligibility_ticket(
        issuer_key=sk,
        launch_id="launch-x",
        tier="OG_PASS",
        bidder_ephemeral="ephem_0x1",
        nullifier=nullifier,
        expires_block=500,
    )
    assert verify_eligibility_ticket(ticket, pk, current_block=450)
    assert not verify_eligibility_ticket(ticket, pk, current_block=501)

    _, other_pk = generate_ed25519_keypair(b"b" * 32)
    assert not verify_eligibility_ticket(ticket, other_pk, current_block=450)
    assert not verify_payload_signature(pk, {"tampered": True}, ticket.signature_hex)


@pytest.mark.parametrize("leaf_count", [1, 2, 3, 5, 6])
def test_merkle_tree_roundtrip_and_tamper(leaf_count: int) -> None:
    leaves = [{"idx": i, "tokens": (i + 1) * 1000} for i in range(leaf_count)]
    root, proofs = build_merkle_tree(leaves)
    for leaf, proof in zip(leaves, proofs):
        assert verify_merkle_proof(leaf, proof, root)
        tampered = {**leaf, "tokens": leaf["tokens"] + 1}
        assert not verify_merkle_proof(tampered, proof, root)
