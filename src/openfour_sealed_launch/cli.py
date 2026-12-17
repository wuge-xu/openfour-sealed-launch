"""CLI for openfour-sealed-launch (simulate, verify, build-dashboard)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .bsc_anchor import fetch_bsc_readonly_anchor, offline_synthetic_anchor
from .dashboard import render_index_html, render_proof_html
from .engine import run_demo_simulation, verify_settlement_receipt


def cmd_simulate(args: argparse.Namespace) -> int:
    if args.online:
        anchor = fetch_bsc_readonly_anchor(network=args.network)
    else:
        anchor = offline_synthetic_anchor(network=f"{args.network}-sim")

    receipt = run_demo_simulation(anchor=anchor)
    verification = verify_settlement_receipt(receipt)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.manifest_out:
        m_path = Path(args.manifest_out)
        m_path.parent.mkdir(parents=True, exist_ok=True)
        m_path.write_text(
            json.dumps(receipt["openfour_manifest"], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(
        json.dumps(
            {
                "ok": verification["passed"],
                "out": str(out_path),
                "anchor_mode": anchor["anchor_mode"],
                "block_number": anchor["block_number"],
                "uniform_clearing_price_wei": receipt["settlement_body"]["uniform_clearing_price_wei"],
                "merkle_root": receipt["settlement_body"]["merkle_root"],
                "verification": verification,
            },
            indent=2,
        )
    )
    return 0 if verification["passed"] else 1


def cmd_verify(args: argparse.Namespace) -> int:
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    verification = verify_settlement_receipt(receipt)
    print(json.dumps(verification, indent=2))
    return 0 if verification["passed"] else 1


def cmd_build_dashboard(args: argparse.Namespace) -> int:
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    verification = verify_settlement_receipt(receipt)
    docs_dir = Path(args.docs_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "index.html").write_text(render_index_html(receipt, verification), encoding="utf-8")
    (docs_dir / "proof.html").write_text(render_proof_html(receipt, verification), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": verification["passed"],
                "index_html": str(docs_dir / "index.html"),
                "proof_html": str(docs_dir / "proof.html"),
            },
            indent=2,
        )
    )
    return 0 if verification["passed"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="openfour-sealed-launch",
        description="Privacy-preserving sealed-commitment meme launch simulator & verifier for BNB Chain / Four.meme.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sim = sub.add_parser("simulate", help="Run deterministic sealed launch simulation and emit signed receipt")
    p_sim.add_argument("--out", default="docs/live_simulation_receipt.json")
    p_sim.add_argument("--manifest-out", default="docs/openfour_manifest.json")
    p_sim.add_argument("--online", action="store_true", help="Anchor simulation to a read-only live BSC RPC block")
    p_sim.add_argument("--network", default="bsc-mainnet", choices=["bsc-mainnet", "bsc-testnet"])
    p_sim.set_defaults(func=cmd_simulate)

    p_ver = sub.add_parser("verify", help="Verify Ed25519 signature, commitments, and Merkle proofs")
    p_ver.add_argument("--receipt", default="docs/live_simulation_receipt.json")
    p_ver.set_defaults(func=cmd_verify)

    p_dash = sub.add_parser("build-dashboard", help="Render zero-dependency docs/index.html & docs/proof.html")
    p_dash.add_argument("--receipt", default="docs/live_simulation_receipt.json")
    p_dash.add_argument("--docs-dir", default="docs")
    p_dash.set_defaults(func=cmd_build_dashboard)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
