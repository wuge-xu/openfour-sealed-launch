# BNB Privacy Hackathon Submission Draft — Four.meme Track (`HackQuest` + Partner Form)

> **Event**: BNB Privacy Hackathon ($65,000 USD Total Pool)  
> **Target Track**: **Four.meme — Private Moves, Public Memes** ($5,000 USD: `$3,000` 1st / `$2,000` 2nd)  
> **HackQuest URL**: `https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon`  
> **Partner Submission Form (from HackQuest track guide)**: `https://forms.gle/PHLkDp7UPaMd7tog8`  
> **Deadline**: `2027-01-15 23:59` (clearly labelled simulation allowed under Four.meme rules)

---

## 1. 4 Core Submission Links

1. **GitHub Repository (`main`)**: `https://github.com/wuge-xu/openfour-sealed-launch` *(independent repository, completely separate from `bsc-nym-anon-rpc`)*
2. **Live App / Website URL (GitHub Pages `main /docs`)**: `https://wuge-xu.github.io/openfour-sealed-launch/` *(Audit Proof: `https://wuge-xu.github.io/openfour-sealed-launch/proof.html` | Manifest: `https://wuge-xu.github.io/openfour-sealed-launch/openfour_manifest.json` | Receipt: `https://wuge-xu.github.io/openfour-sealed-launch/live_simulation_receipt.json`)*
3. **Demo Video (`88.97s`, 1080p H.264/AAC, `edge-tts` English narration)**:
   - GitHub Pages Direct MP4: `https://wuge-xu.github.io/openfour-sealed-launch/demo/openfour-sealed-launch-demo.mp4`
   - GitHub Repo Blob: `https://github.com/wuge-xu/openfour-sealed-launch/blob/main/docs/demo/openfour-sealed-launch-demo.mp4`
   - Local File Path: `workspace/hackathon_mvps/bnb_privacy_fourmeme/docs/demo/openfour-sealed-launch-demo.mp4` *(upload to YouTube/Loom or directly if form accepts MP4)*
4. **X (Twitter) Post**: *(Draft in Section 4 below — publish from account & paste URL at submission)*

---

## 2. Independent Project Verification Checklist

- [x] **Independent Codebase & Use Case**: `openfour-sealed-launch` (`workspace/hackathon_mvps/bnb_privacy_fourmeme/`), completely distinct from `bsc-nym-anon-rpc` (Nym network-layer RPC proxy)
- [x] **MIT License & Prior Work Attribution**: `LICENSE` + `ARCHITECTURE.md`
- [x] **Explicitly Labelled Simulation vs Live Components**: `SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS` + `LIVE_BSC_READONLY_ANCHOR` (`BSC Mainnet block #139,872,330`, `chainId=56`, `block_hash=0x7dc7ebe83dba0c0c992387aef939e7f0f74bad03b961c10cec85b476f212fc85`)
- [x] **Offline Unit Tests**: `.venv\Scripts\python.exe -m pytest workspace/hackathon_mvps/bnb_privacy_fourmeme/tests -v` -> `12/12` passing
- [x] **Headless Chrome WebCrypto Verification & 1440x900 Screenshots**: `docs/demo/dashboard_top.png`, `docs/demo/dashboard_verifier.png`, `docs/demo/proof_top.png`, `docs/demo/openfour_dashboard.png`, `docs/demo/openfour_proof.png` (`0` console/page errors, `crypto.subtle.digest` commitment + Merkle proof pass)
- [x] **1080p H.264/AAC Narrated Demo Video**: `docs/demo/openfour-sealed-launch-demo.mp4` (`88.97s`, `1920x1080`, `edge-tts` English narration covering pytest `12/12`, CLI commit/reveal/settle/verify, BSC `#139,872,330` anchor, simulation labels, and browser WebCrypto Merkle proof check)
- [x] **Leak Guard**: `.venv\Scripts\python.exe scripts/leak_guard.py workspace/hackathon_mvps/bnb_privacy_fourmeme` -> `0` leaks
- [x] **Push Public GitHub Repo (`wuge-xu/openfour-sealed-launch`) & Enable GitHub Pages (`main /docs`)**: Live `HTTP 200` across `index.html`, `proof.html`, `openfour_manifest.json`, `live_simulation_receipt.json`, and `demo/openfour-sealed-launch-demo.mp4`
- [ ] **Post X Announcement & Submit HackQuest (`https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon`) + Google Form (`https://forms.gle/PHLkDp7UPaMd7tog8`)**

---

## 3. Copy-Paste Fields — HackQuest & Partner Google Form (`https://forms.gle/PHLkDp7UPaMd7tog8`)

### A. HackQuest Submission Fields
- **Project Name**: `OpenFour Sealed Launch`
- **Tagline**: `Anti-sniper sealed-commitment fair meme launch simulator & WebCrypto Merkle/Ed25519 verifier for BNB Chain & Four.meme.`
- **Track**: `Four.meme — Private Moves, Public Memes`
- **GitHub Repository URL**: `https://github.com/wuge-xu/openfour-sealed-launch`
- **Live Demo / Website URL**: `https://wuge-xu.github.io/openfour-sealed-launch/`
- **Demo Video URL**: `https://wuge-xu.github.io/openfour-sealed-launch/demo/openfour-sealed-launch-demo.mp4` *(or upload `workspace/hackathon_mvps/bnb_privacy_fourmeme/docs/demo/openfour-sealed-launch-demo.mp4`)*
- **X (Twitter) Post URL**: *(paste live X post URL after publishing Section 4 draft)*
- **Description**:
  > `OpenFour Sealed Launch` brings sealed-commitment privacy and auditable fairness to BNB Chain memecoin launches. During the commit phase, buyers submit salted `SHA-256` commitments and unlinkable `Ed25519` blind-nullifier eligibility tickets—keeping bid amounts, max prices, and main holder wallets completely hidden from mempool snipers and wallet-cluster trackers. Settlement runs an arrival-order-invariant uniform clearing algorithm with `max_wallet_bps` anti-whale caps, publishes a binary `SHA-256` Merkle tree of allocations, signs the receipt with `Ed25519`, anchors to a live read-only BSC block (`#139,872,330`), and lets any participant verify both their commitment preimage and Merkle proof directly in a zero-dependency browser WebCrypto dashboard. All simulated vs live read-only components are explicitly labelled (`SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS` vs `LIVE_BSC_READONLY_ANCHOR`).

### B. Four.meme Partner Google Form Fields (`https://forms.gle/PHLkDp7UPaMd7tog8`)
- **Project Name**: `OpenFour Sealed Launch`
- **Selected Track / Partner**: `Four.meme — Private Moves, Public Memes ($5,000 Track)`
- **One-Line Summary**: `Anti-sniper sealed-commitment fair meme launch simulator & browser WebCrypto Merkle/Ed25519 verifier for BNB Chain & Four.meme.`
- **GitHub Repo Link**: `https://github.com/wuge-xu/openfour-sealed-launch`
- **Live Demo / App Link**: `https://wuge-xu.github.io/openfour-sealed-launch/`
- **Demo Video Link / File**: `https://wuge-xu.github.io/openfour-sealed-launch/demo/openfour-sealed-launch-demo.mp4` (local: `workspace/hackathon_mvps/bnb_privacy_fourmeme/docs/demo/openfour-sealed-launch-demo.mp4`)
- **Architecture & Simulation Disclosure**:
  > - **Simulated Off-Chain Engine (`SIMULATED_LAUNCH_WITH_SYNTHETIC_ASSETS`)**: Salted `SHA-256` sealed bid commit-reveal, unlinkable `Ed25519` blind-nullifier token-gating, order-invariant uniform clearing (`140.0 Gwei`), `20.0%` (`max_wallet_bps=2000`) anti-whale cap, and binary Merkle tree proof generation using synthetic `CFROG` assets (`0` mainnet funds spent).
  > - **Live Read-Only BSC Anchor (`LIVE_BSC_READONLY_ANCHOR`)**: Public BSC Mainnet JSON-RPC (`chainId=56`) block `#139,872,330` (`0x7dc7ebe83dba0c0c992387aef939e7f0f74bad03b961c10cec85b476f212fc85`).
  > - **OpenFour Integration Artifact**: `docs/openfour_manifest.json` (`openfour.sealed-launch.manifest.v1`) mapping launch & anti-sniper parameters to OpenFour Hub / Boost.
- **Verification Evidence Summary**: `12/12` offline `pytest` passing, `0` secrets (`leak_guard.py`), `0` console/page errors in headless Chrome WebCrypto `crypto.subtle.digest` verification.

---

## 4. X (Twitter) Draft Post

```text
Built OpenFour Sealed Launch for the @BNBCHAIN Privacy Hackathon (@four_meme_ Private Moves, Public Memes track)!

Public meme launches get sniped in the mempool & dox early holder wallets. Our prototype fixes both:
- Salted SHA-256 sealed bids + arrival-order-invariant uniform clearing
- Unlinkable Ed25519 blind-nullifier eligibility tickets
- Client-side WebCrypto Merkle proof verifier anchored to live BSC block #139,872,330

Live Verifier: https://wuge-xu.github.io/openfour-sealed-launch/
Repo: https://github.com/wuge-xu/openfour-sealed-launch

#BNBChain #FourMeme #OpenFour #Privacy #Web3
```
