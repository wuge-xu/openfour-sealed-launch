"""OpenFour Hub / Boost launch manifest adapter & anti-sniper guardrail validator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class OpenFourLaunchConfig:
    """Configuration for a privacy-preserving sealed-commitment meme launch aligned with OpenFour Hub/Boost."""

    launch_id: str
    token_name: str
    token_symbol: str
    total_supply_tokens: int
    launch_supply_tokens: int
    reserve_price_wei_per_token: int
    max_wallet_bps: int = 500  # 5.00% max allocation per nullifier/ephemeral
    commit_window_blocks: int = 100
    reveal_window_blocks: int = 50
    token_gated: bool = True
    graduation_target_bnb_wei: int = 24 * 10**18
    router_target: str = "OpenFour Boost (Simulated Anti-Sniper Hook)"

    def validate(self) -> None:
        if not self.launch_id.strip():
            raise ValueError("launch_id must be non-empty")
        if self.total_supply_tokens <= 0 or self.launch_supply_tokens <= 0:
            raise ValueError("token supplies must be positive")
        if self.launch_supply_tokens > self.total_supply_tokens:
            raise ValueError("launch_supply_tokens cannot exceed total_supply_tokens")
        if self.reserve_price_wei_per_token <= 0:
            raise ValueError("reserve_price_wei_per_token must be positive")
        if not (50 <= self.max_wallet_bps <= 2000):
            raise ValueError("max_wallet_bps must be between 50 (0.5%) and 2000 (20%)")
        if self.commit_window_blocks < 10 or self.reveal_window_blocks < 10:
            raise ValueError("commit and reveal windows must be >= 10 blocks")


def export_openfour_manifest(
    config: OpenFourLaunchConfig,
    *,
    anchor: dict[str, Any],
    merkle_root: str,
    auditor_pubkey_hex: str,
) -> dict[str, Any]:
    """Export an OpenFour Hub/Boost compatible launch descriptor with explicit simulation labelling."""
    config.validate()
    return {
        "schema": "openfour.sealed-launch.manifest.v1",
        "partner_ecosystem": "Four.meme / OpenFour Hub & Boost (BNB Smart Chain)",
        "simulation_notice": (
            "SIMULATED LAUNCH ENGINE WITH SYNTHETIC ASSETS: Bid commit-reveal, clearing, and Merkle proofs "
            "run deterministically off-chain without mainnet token purchases; optional BSC block anchor is read-only."
        ),
        "components": {
            "commit_reveal_clearing": "SIMULATED_OFFCHAIN_CRYPTO_ENGINE",
            "selective_disclosure_gate": "SIMULATED_ED25519_BLIND_NULLIFIER",
            "bsc_block_anchor": anchor.get("anchor_mode", "OFFLINE_SYNTHETIC_ANCHOR"),
        },
        "launch_config": asdict(config),
        "privacy_model": {
            "private_during_commit": [
                "bid_amount_bnb_wei",
                "max_price_wei_per_token",
                "bidder_main_wallet_identity",
            ],
            "public_after_reveal": [
                "commitment_hashes",
                "nullifiers (unlinkable to main wallet)",
                "uniform_clearing_price_wei_per_token",
                "merkle_root_of_allocations",
            ],
            "verifiable_by_anyone": [
                "sha256_commit_reveal_binding",
                "order_invariant_uniform_clearing_math",
                "per_participant_merkle_inclusion_proof",
                "ed25519_auditor_attestation",
            ],
        },
        "settlement_anchor": {
            "merkle_root": merkle_root,
            "auditor_pubkey_hex": auditor_pubkey_hex,
            "bsc_network": anchor.get("network"),
            "bsc_chain_id": anchor.get("chain_id"),
            "bsc_block_number": anchor.get("block_number"),
            "bsc_block_hash": anchor.get("block_hash"),
        },
    }
