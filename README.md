# OpenFour Sealed Launch

> **BNB Privacy Hackathon** ($65,000 USD Pool) — **Four.meme Track**: *Private Moves, Public Memes ($5,000 USD: $3,000 1st / $2,000 2nd)*  
> **Partner Ecosystem**: Four.meme / OpenFour Hub & Boost (BNB Smart Chain)

**`openfour-sealed-launch`** is a privacy-preserving, anti-sniper **sealed-commitment fair memecoin launch simulator & cryptographic verifier** built for BNB Chain and OpenFour. It eliminates mempool sniping, front-running, and wallet-cluster doxxing during meme token launches while keeping clearing rules and allocations 100% publicly auditable via salted `SHA-256` commitments, unlinkable `Ed25519` blind-nullifier eligibility tickets, binary Merkle inclusion proofs, and an optional **read-only live BSC RPC block anchor**.

---

## Clear Simulation & Component Labelling

Per the Four.meme track requirements, simulated vs live components are explicitly separated:
- **Simulated Off-Chain Crypto Engine (`SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS`)**: Sealed bid commit-reveal, uniform price / max-wallet-BPS clearing, blind-nullifier token-gating, and Merkle proof generation run deterministically off-chain using synthetic test assets (`CFROG`). No mainnet token purchase or real funds are required.
- **Read-Only Live BSC Block Anchor (`LIVE_BSC_READONLY_ANCHOR`, optional `--online`)**: Queries public BNB Smart Chain JSON-RPC (`eth_chainId`, `eth_blockNumber`, `eth_getBlockByNumber`, `eth_gasPrice`) to anchor the simulated launch window and timestamp to a real BSC block (`#139,872,330` on BSC Mainnet `chainId=56` in `docs/live_simulation_receipt.json`).

---

## Quickstart

### 1. Install
```bash
python -m pip install -e ".[dev]"
```

### 2. Run Offline Unit Tests (`12/12` passing)
```bash
pytest tests -v
```

### 3. Run Simulation, Verify Cryptographic Receipt & Build Interactive Web Dashboard
```bash
# Run deterministic simulation anchored to live read-only BSC Mainnet block
openfour-sealed-launch simulate --online --network bsc-mainnet \
  --out docs/live_simulation_receipt.json \
  --manifest-out docs/openfour_manifest.json

# Verify Ed25519 signature, nullifier uniqueness, commitment bindings, and all Merkle proofs
openfour-sealed-launch verify --receipt docs/live_simulation_receipt.json

# Build zero-dependency static HTML dashboard + client-side WebCrypto SHA-256 & Merkle verifier
openfour-sealed-launch build-dashboard --receipt docs/live_simulation_receipt.json --docs-dir docs
```

Open `docs/index.html` via any local static server (e.g. `python -m http.server -d docs 8080`) or the live GitHub Pages deployment at `https://wuge-xu.github.io/openfour-sealed-launch/` and click **Verify Proof** on any row to recompute the `SHA-256` bid commitment and binary Merkle path directly in the browser via `crypto.subtle.digest`.

---

## Privacy & Threat Model Summary

| Phase / Artifact | What Stays Private | What Is Public | How Anyone Verifies Rules |
|---|---|---|---|
| **Commit Window** | `amount_bnb_wei`, `max_price_wei`, main holder wallet | Salted `SHA-256` commitment hash, ephemeral key, unlinkable per-launch `nullifier` | Verify `Ed25519` eligibility ticket signature & nullifier uniqueness |
| **Reveal & Clearing** | Unlinked main holder wallet remains hidden | Revealed bid terms, uniform clearing price, Merkle root | Arrival-order-invariant clearing sorted by `(max_price_wei DESC, commitment_hash ASC)` + `max_wallet_bps` cap |
| **Settlement Audit** | Off-chain holder secret preimage | `docs/live_simulation_receipt.json` & `Ed25519` auditor signature | Per-bidder Merkle inclusion proof + browser WebCrypto `crypto.subtle.digest` check |

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full threat model, OpenFour Hub/Boost integration path, known limitations, misuse risks, prior work attribution, and next milestone.

---

## Repository Layout

- `src/openfour_sealed_launch/`
  - `crypto.py` — Canonical JSON, salted `SHA-256` bid commitments, per-launch unlinkable nullifiers, `PyNaCl` Ed25519 signing/verification, and binary Merkle tree + inclusion proofs
  - `engine.py` — `SealedLaunchSession` (commit, reveal, order-invariant uniform clearing, anti-whale `max_wallet_bps` cap, `verify_settlement_receipt`)
  - `openfour_adapter.py` — OpenFour Hub / Boost launch config validator & manifest exporter
  - `bsc_anchor.py` — Optional read-only BSC Mainnet/Testnet JSON-RPC block anchor
  - `dashboard.py` — Static HTML generator with embedded vanilla-JS WebCrypto SHA-256 + Merkle proof verifier
  - `cli.py` — `simulate`, `verify`, `build-dashboard` commands
- `tests/` — `12` offline `pytest` unit tests
- `scripts/` — `capture_demo_screenshots.py` (1440x900 Playwright Chrome captures) and `make_demo_video.py` (1080p H.264/AAC narrated demo builder)
- `docs/` — Live BSC-anchored receipt (`live_simulation_receipt.json`), `openfour_manifest.json`, static WebCrypto verifier (`index.html`, `proof.html`), 1440x900 Chrome screenshots (`docs/demo/*.png`), and 89s narrated 1080p MP4 (`docs/demo/openfour-sealed-launch-demo.mp4`)
- `LICENSE` — MIT License
