# BNB Privacy Hackathon Submission Draft — Four.meme Track (`HackQuest` + Partner Form)

> **Event**: BNB Privacy Hackathon ($65,000 USD Total Pool)  
> **Target Track**: **Four.meme — Private Moves, Public Memes** ($5,000 USD: `$3,000` 1st / `$2,000` 2nd)  
> **HackQuest URL**: `https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon`  
> **Partner Submission Form (from HackQuest track guide)**: `https://forms.gle/PHLkDp7UPaMd7tog8`  
> **Deadline**: `2027-01-15 23:59` (clearly labelled simulation allowed under Four.meme rules)

---

## 1. Independent Project Verification Checklist

- [x] **Independent Codebase & Use Case**: `openfour-sealed-launch` (`workspace/hackathon_mvps/bnb_privacy_fourmeme/`), distinct from `bsc-nym-anon-rpc` (Nym network-layer RPC proxy)
- [x] **MIT License & Prior Work Attribution**: `LICENSE` + `ARCHITECTURE.md`
- [x] **Explicitly Labelled Simulation vs Live Components**: `SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS` + `LIVE_BSC_READONLY_ANCHOR` (`BSC Mainnet block #139,872,330`, `chainId=56`)
- [x] **Offline Unit Tests**: `pytest tests -v` -> `12/12` passing
- [x] **Headless Chrome WebCrypto Verification & Screenshots**: `docs/demo/openfour_dashboard.png`, `docs/demo/openfour_proof.png` (`0` page errors, `crypto.subtle.digest` commitment + Merkle proof pass)
- [x] **Leak Guard**: `python scripts/leak_guard.py workspace/hackathon_mvps/bnb_privacy_fourmeme` -> `0` leaks
- [ ] **Push Public GitHub Repo (`wuge-xu/openfour-sealed-launch`) & Enable GitHub Pages (`docs/`)**
- [ ] **Record 2–3 Minute Demo Video + Post X Announcement + Submit HackQuest & Google Form (`https://forms.gle/PHLkDp7UPaMd7tog8`)**

---

## 2. Copy-Paste Submission Fields

- **Project Name**: `OpenFour Sealed Launch`
- **Tagline**: `Anti-sniper sealed-commitment fair meme launch simulator & WebCrypto Merkle/Ed25519 verifier for BNB Chain & Four.meme.`
- **Track**: `Four.meme — Private Moves, Public Memes`
- **Description**:
  > `OpenFour Sealed Launch` brings sealed-commitment privacy and auditable fairness to BNB Chain memecoin launches. During the commit phase, buyers submit salted `SHA-256` commitments and unlinkable `Ed25519` blind-nullifier eligibility tickets—keeping bid amounts, max prices, and main holder wallets completely hidden from mempool snipers and wallet-cluster trackers. Settlement runs an arrival-order-invariant uniform clearing algorithm with `max_wallet_bps` anti-whale caps, publishes a binary `SHA-256` Merkle tree of allocations, signs the receipt with `Ed25519`, anchors to a live read-only BSC block (`#139,872,330`), and lets any participant verify both their commitment preimage and Merkle proof directly in a zero-dependency browser WebCrypto dashboard. All simulated vs live read-only components are explicitly labelled.

---

## 3. X (Twitter) Draft Post

```text
Built OpenFour Sealed Launch for the @BNBCHAIN Privacy Hackathon (@four_meme_ Private Moves, Public Memes track)!

Public meme launches get sniped in the mempool & dox early holder wallets. Our prototype fixes both:
- Salted SHA-256 sealed bids + arrival-order-invariant uniform clearing
- Unlinkable Ed25519 blind-nullifier eligibility tickets
- Client-side WebCrypto Merkle proof verifier anchored to live BSC block #139,872,330

#BNBChain #FourMeme #OpenFour #Privacy #Web3
```
