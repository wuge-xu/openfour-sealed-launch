"""Offline tests for CLI subcommands, mocked BSC read-only anchor, and static dashboard HTML."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from openfour_sealed_launch.cli import main


def test_cli_simulate_verify_and_dashboard(tmp_path: Path) -> None:
    receipt_path = tmp_path / "docs" / "receipt.json"
    manifest_path = tmp_path / "docs" / "manifest.json"
    docs_dir = tmp_path / "docs"

    rc = main(["simulate", "--out", str(receipt_path), "--manifest-out", str(manifest_path)])
    assert rc == 0
    assert receipt_path.exists()
    assert manifest_path.exists()

    rc_ver = main(["verify", "--receipt", str(receipt_path)])
    assert rc_ver == 0

    rc_dash = main(["build-dashboard", "--receipt", str(receipt_path), "--docs-dir", str(docs_dir)])
    assert rc_dash == 0

    idx_html = (docs_dir / "index.html").read_text(encoding="utf-8")
    proof_html = (docs_dir / "proof.html").read_text(encoding="utf-8")
    assert "SIMULATED LAUNCH" in idx_html
    assert "crypto.subtle.digest" in idx_html
    assert "OpenFour Sealed Launch" in idx_html
    assert "Cryptographic Settlement &amp; Public Commit Log Proof" in proof_html


def test_cli_simulate_online_mocked_bsc_anchor(tmp_path: Path) -> None:
    mock_anchor = {
        "anchor_mode": "LIVE_BSC_READONLY_ANCHOR",
        "simulated": False,
        "network": "bsc-mainnet",
        "rpc_url": "https://bsc-dataseed.binance.org",
        "chain_id": 56,
        "chain_id_hex": "0x38",
        "block_number": 71_234_567,
        "block_hash": "0x" + "ab" * 32,
        "block_timestamp": 1_797_600_000,
        "gas_price_wei": 100_000_000,
        "fetched_utc": "2026-12-17T12:20:00Z",
    }
    receipt_path = tmp_path / "live_receipt.json"
    with patch("openfour_sealed_launch.cli.fetch_bsc_readonly_anchor", return_value=mock_anchor):
        rc = main(["simulate", "--online", "--network", "bsc-mainnet", "--out", str(receipt_path), "--manifest-out", ""])
    assert rc == 0
    loaded = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert loaded["settlement_body"]["bsc_anchor"]["anchor_mode"] == "LIVE_BSC_READONLY_ANCHOR"
    assert loaded["settlement_body"]["bsc_anchor"]["chain_id"] == 56
