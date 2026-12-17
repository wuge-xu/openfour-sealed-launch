# Architecture, Threat Model & OpenFour Integration

## 1. Target User & Problem
Memecoin creators and community participants on **BNB Smart Chain / Four.meme (OpenFour)** face three structural privacy & fairness failures on transparent public mempools:
1. **Mempool Sniping & Gas Bribes**: Bots inspect pending launch buys and front-run organic community buyers on block 0.
2. **Wallet-Cluster Doxxing**: Whitelist or token-gated launches force early holders to interact directly from their main treasury/identity wallets, permanently linking social identity to speculative positions.
3. **Opaque Off-Chain Allocations**: Centralized allowlists leave participants unable to verify whether allocations respected anti-whale caps or uniform pricing.

## 2. Cryptographic Architecture & Privacy Model

```text
Holder Main Wallet (Private, Off-Chain)
   │  derives holder_secret_hex -> nullifier = SHA256("openfour-eligibility-nullifier-v1" || launch_id || holder_secret_hex)
   ▼
Eligibility Issuer (Ed25519 Blind-Nullifier Ticket)
   │  binds ONLY (launch_id, tier, bidder_ephemeral, nullifier, expires_block)
   ▼
SealedLaunchSession.submit_commitment()  [Commit Window]
   │  publishes ONLY commitment_hash = SHA256(canonical_json({launch_id, bidder_ephemeral, amount_bnb_wei, max_price_wei, salt_hex}))
   │  ZERO amount/price/main-wallet data in public_commitments
   ▼
SealedLaunchSession.reveal_bid() + settle()  [Reveal & Clearing]
   │  1. Verifies commitment_hash preimages
   │  2. Sorts by (max_price_wei DESC, commitment_hash ASC) -> arrival/block order ignored (anti-sniper)
   │  3. Enforces max_wallet_bps cap + computes uniform clearing price + pro-rata scaling
   │  4. Builds binary SHA-256 Merkle tree + signs settlement_body with Ed25519 auditor key
   ▼
Optional Read-Only BSC Anchor (--online) + Browser WebCrypto Verifier (docs/index.html)
```

## 3. Labelled Simulated vs Live Components
- **Simulated**: `SealedLaunchSession`, `OpenFourLaunchConfig` bonding-curve graduation cap, and `CFROG` synthetic launch dataset (`SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS`).
- **Live (Read-Only)**: `fetch_bsc_readonly_anchor()` fetches live `eth_chainId`, `eth_blockNumber`, `eth_getBlockByNumber`, and `eth_gasPrice` from public BSC RPCs with zero private keys and `$0.00` gas.

## 4. Path to OpenFour Hub / Boost Integration
- `openfour_adapter.py` exports `openfour.sealed-launch.manifest.v1` (`docs/openfour_manifest.json`) mapping `launch_supply_tokens`, `max_wallet_bps`, `graduation_target_bnb_wei`, `commit_window_blocks`, and `reveal_window_blocks` directly onto OpenFour Boost launch parameters.
- An OpenFour Boost pre-launch hook contract on BSC can ingest `merkle_root` and `uniform_clearing_price_wei` to settle claimed allocations into the public Four.meme bonding curve at graduation.

## 5. Known Limitations & Misuse Risks
- **Coordinator Liveness / Censorship**: In this off-chain simulator, a malicious coordinator could withhold commits before revealing; mitigating this on-chain requires submitting `commitment_hash` directly to a BSC commit contract or DA layer.
- **Reveal Free-Option Griefing**: A bidder can commit and intentionally refuse to reveal after observing market sentiment. Production OpenFour Boost contracts should require a refundable BNB bond forfeited on non-reveal.
- **Misuse Risk — Sybil Ticket Farming**: While per-launch nullifiers prevent single-ticket replay, weak off-chain snapshot checks during ticket issuance could allow Sybil wallets to obtain multiple tickets. Production deployments should pair ticket issuance with snapshot balance/stake proofs or ZK-membership proofs.

## 6. Prior Work & Attribution
- Built on standard cryptographic primitives (`SHA-256` per FIPS 180-4, `Ed25519` via `PyNaCl`/libsodium, and WebCrypto `SubtleCrypto` in modern browsers).
- Designed independently for the **BNB Privacy Hackathon — Four.meme Track** alongside the **OpenFour Builder Guide** specification. All code and tests in `src/openfour_sealed_launch/` and `tests/` are original MIT-licensed work.

## 7. Next Milestone
Deploy a minimal Solidity `OpenFourSealedLaunchHook.sol` on BSC Testnet (`chainId 97`) that stores `bytes32 commitHash` on-chain with a small BNB reveal-bond and verifies the Merkle root on settlement before routing liquidity to OpenFour Boost.
