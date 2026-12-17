"""Zero-dependency static HTML dashboard & interactive WebCrypto verifier for OpenFour Sealed Launch."""

from __future__ import annotations

import html
import json
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def render_index_html(receipt: dict[str, Any], verification: dict[str, Any]) -> str:
    """Render docs/index.html with interactive client-side WebCrypto SHA-256 & Merkle proof verification."""
    body = receipt.get("settlement_body", {})
    anchor = body.get("bsc_anchor", {})
    allocations = receipt.get("allocations", [])
    revealed = {r["commitment_hash"]: r for r in receipt.get("revealed_bids", [])}
    openfour = receipt.get("openfour_manifest", {})

    rows_html = []
    client_dataset = []
    for entry in allocations:
        leaf = entry.get("leaf", {})
        proof = entry.get("merkle_proof", [])
        ch = leaf.get("commitment_hash", "")
        rev = revealed.get(ch, {})
        amt_bnb = int(rev.get("amount_bnb_wei", "0")) / 1e18
        max_p_gwei = int(rev.get("max_price_wei", "0")) / 1e9
        paid_bnb = int(leaf.get("paid_bnb_wei", 0)) / 1e18
        refund_bnb = int(leaf.get("refund_bnb_wei", 0)) / 1e18

        rows_html.append(
            f"""<tr>
              <td><code>{_esc(leaf.get('bidder_ephemeral'))}</code></td>
              <td><span class="pill">{_esc(leaf.get('tier'))}</span></td>
              <td><code>{_esc(ch[:14])}…</code></td>
              <td>{amt_bnb:.2f} BNB</td>
              <td>{max_p_gwei:.1f} Gwei</td>
              <td><strong>{int(leaf.get('allocated_tokens', 0)):,}</strong></td>
              <td>{paid_bnb:.4f} BNB</td>
              <td>{refund_bnb:.4f} BNB</td>
              <td><button class="btn-sm" onclick="loadVerifier('{_esc(ch)}')">Verify Proof</button></td>
            </tr>"""
        )
        client_dataset.append(
            {
                "commitment_hash": ch,
                "launch_id": body.get("launch_id"),
                "bidder_ephemeral": rev.get("bidder_ephemeral"),
                "amount_bnb_wei": rev.get("amount_bnb_wei"),
                "max_price_wei": rev.get("max_price_wei"),
                "salt_hex": rev.get("salt_hex"),
                "leaf": leaf,
                "merkle_proof": proof,
                "merkle_root": body.get("merkle_root"),
            }
        )

    passed = bool(verification.get("passed"))
    badge_cls = "ok" if passed else "bad"
    badge_txt = "ED25519 + MERKLE VERIFIED" if passed else "VERIFICATION FAILED"
    clearing_gwei = int(body.get("uniform_clearing_price_wei", "0")) / 1e9
    raised_bnb = int(body.get("total_raised_bnb_wei", "0")) / 1e18
    anchor_mode = anchor.get("anchor_mode", "OFFLINE_SYNTHETIC_ANCHOR")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="data:," />
  <title>OpenFour Sealed Launch — Private Moves, Public Memes (BNB Chain)</title>
  <style>
    :root {{
      --bg: #0b0f14; --card: #121922; --border: #233042; --text: #e6edf3;
      --muted: #8b9bb0; --accent: #f0b90b; --ok: #2ea043; --bad: #f85149; --code: #182230;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; padding: 28px 20px 64px; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 24px; }}
    h1 {{ margin: 0 0 6px; font-size: 1.65rem; }}
    .sub {{ color: var(--muted); font-size: 0.95rem; }}
    .badges {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    .badge {{ padding: 6px 12px; border-radius: 999px; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.03em; border: 1px solid var(--border); background: var(--card); }}
    .badge.ok {{ border-color: var(--ok); color: #7ee787; }}
    .badge.bad {{ border-color: var(--bad); color: #ffa198; }}
    .badge.sim {{ border-color: var(--accent); color: var(--accent); }}
    .notice {{ background: rgba(240, 185, 11, 0.09); border: 1px solid rgba(240, 185, 11, 0.45); border-radius: 10px; padding: 14px 16px; margin-bottom: 22px; font-size: 0.92rem; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 24px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
    .k {{ color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }}
    .v {{ font-size: 1.25rem; font-weight: 700; margin-top: 4px; word-break: break-all; }}
    h2 {{ font-size: 1.2rem; margin: 28px 0 12px; color: var(--accent); }}
    table {{ width: 100%; border-collapse: collapse; background: var(--card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; font-size: 0.9rem; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ background: #161f2b; color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }}
    code {{ background: var(--code); padding: 2px 6px; border-radius: 5px; font-size: 0.84em; }}
    .pill {{ background: #1b2838; color: #9ecbff; padding: 3px 8px; border-radius: 6px; font-size: 0.78rem; }}
    .btn-sm {{ background: var(--accent); color: #111; border: none; padding: 6px 10px; border-radius: 6px; font-weight: 700; cursor: pointer; font-size: 0.8rem; }}
    .btn-sm:hover {{ filter: brightness(1.08); }}
    .verifier {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-top: 16px; }}
    pre {{ background: #080c10; border: 1px solid var(--border); border-radius: 8px; padding: 12px; overflow-x: auto; font-size: 0.82rem; }}
    a {{ color: var(--accent); }}
    .three-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
    ul {{ margin: 8px 0 0; padding-left: 18px; }}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>OpenFour Sealed Launch</h1>
      <div class="sub">BNB Privacy Hackathon — Four.meme Track ($5,000) · Sealed-Commitment Fair Meme Launch &amp; Merkle Verifier</div>
    </div>
    <div class="badges">
      <span class="badge {badge_cls}">{badge_txt}</span>
      <span class="badge sim">SIMULATED LAUNCH + {_esc(anchor_mode)}</span>
    </div>
  </header>

  <div class="notice">
    <strong>Transparency &amp; Simulation Disclosure:</strong>
    {_esc(openfour.get("simulation_notice", ""))}
    <br/>Nav: <a href="index.html">Interactive Simulator &amp; Verifier</a> · <a href="proof.html">Full Signed Receipt &amp; Commitments</a> · <a href="live_simulation_receipt.json">Raw Receipt JSON</a> · <a href="openfour_manifest.json">OpenFour Manifest JSON</a> · <a href="demo/openfour-sealed-launch-demo.mp4">Demo Video (MP4)</a>
  </div>

  <div class="grid">
    <div class="card"><div class="k">Launch ID &amp; Symbol</div><div class="v">{_esc(body.get('launch_id'))} ({_esc(body.get('token_symbol'))})</div></div>
    <div class="card"><div class="k">Uniform Clearing Price</div><div class="v">{clearing_gwei:.1f} Gwei / token</div></div>
    <div class="card"><div class="k">Simulated BNB Raised</div><div class="v">{raised_bnb:.4f} BNB (synth)</div></div>
    <div class="card"><div class="k">Total Allocated Tokens</div><div class="v">{int(body.get('total_allocated_tokens', 0)):,}</div></div>
    <div class="card"><div class="k">BSC Anchor Block</div><div class="v">#{_esc(anchor.get('block_number'))} (chainId {_esc(anchor.get('chain_id'))})</div></div>
    <div class="card"><div class="k">Merkle Root</div><div class="v" style="font-size:0.85rem;"><code>{_esc(body.get('merkle_root'))}</code></div></div>
  </div>

  <h2>1. Privacy &amp; Threat Model (30% Rubric Core)</h2>
  <div class="three-col">
    <div class="card">
      <div class="k">Private During Commit Window</div>
      <ul>
        <li><code>amount_bnb_wei</code> &amp; <code>max_price_wei</code> hidden behind salted SHA-256 commitment</li>
        <li>Bidder main wallet never touches public commit log (ephemeral key + blind nullifier only)</li>
        <li>Prevents mempool sniping, front-running, and KOL wallet doxxing</li>
      </ul>
    </div>
    <div class="card">
      <div class="k">Public After Reveal Window</div>
      <ul>
        <li>Salted commitment hashes &amp; unlinkable per-launch nullifiers</li>
        <li>Arrival-order-invariant uniform clearing price</li>
        <li>Total allocated tokens &amp; binary SHA-256 Merkle root</li>
      </ul>
    </div>
    <div class="card">
      <div class="k">Verifiable By Anyone</div>
      <ul>
        <li>SHA-256 commit-reveal preimage binding</li>
        <li>Max-wallet BPS anti-whale cap ({int(openfour.get('launch_config', {}).get('max_wallet_bps', 2000)) / 100:.1f}%)</li>
        <li>Per-participant Merkle inclusion proof + Ed25519 auditor signature</li>
      </ul>
    </div>
  </div>

  <h2>2. Anti-Sniper Order-Invariant Allocations (Simulated Synthetic Bids)</h2>
  <table>
    <thead>
      <tr>
        <th>Ephemeral Bidder</th><th>Tier</th><th>Commitment</th><th>Bid Cap (BNB)</th><th>Max Price</th><th>Allocated Tokens</th><th>Paid (BNB)</th><th>Refund (BNB)</th><th>Audit</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>

  <h2>3. Live Browser-Side WebCrypto SHA-256 &amp; Merkle Proof Verifier</h2>
  <div class="verifier">
    <p style="margin-top:0;color:var(--muted);">Click <strong>Verify Proof</strong> on any row above to recompute both the salted <code>SHA-256</code> bid commitment and the full binary Merkle path to the signed root directly inside your browser using <code>crypto.subtle.digest</code>.</p>
    <div id="verify-status" class="badge">Select a row above to verify...</div>
    <pre id="verify-output">{{}}</pre>
  </div>
</div>

<script>
const RECEIPT_ROWS = {json.dumps(client_dataset, ensure_ascii=False)};

async function sha256Hex(str) {{
  const buf = new TextEncoder().encode(str);
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, "0")).join("");
}}

function canonicalJson(obj) {{
  if (Array.isArray(obj)) return "[" + obj.map(canonicalJson).join(",") + "]";
  if (obj !== null && typeof obj === "object") {{
    const keys = Object.keys(obj).sort();
    return "{{" + keys.map(k => JSON.stringify(k) + ":" + canonicalJson(obj[k])).join(",") + "}}";
  }}
  return JSON.stringify(obj);
}}

async function loadVerifier(commitHash) {{
  const row = RECEIPT_ROWS.find(r => r.commitment_hash === commitHash);
  const stEl = document.getElementById("verify-status");
  const outEl = document.getElementById("verify-output");
  if (!row) return;

  const commitPayload = {{
    domain: "openfour-sealed-bid-v1",
    launch_id: row.launch_id,
    bidder_ephemeral: row.bidder_ephemeral.toLowerCase(),
    amount_bnb_wei: String(row.amount_bnb_wei),
    max_price_wei: String(row.max_price_wei),
    salt_hex: row.salt_hex.toLowerCase()
  }};
  const recomputedCommit = await sha256Hex(canonicalJson(commitPayload));
  const commitMatch = recomputedCommit === row.commitment_hash;

  let cur = await sha256Hex("openfour-merkle-leaf-v1:" + canonicalJson(row.leaf));
  for (const step of row.merkle_proof) {{
    if (step.position === "right") {{
      cur = await sha256Hex("openfour-merkle-node-v1:" + cur + ":" + step.hash);
    }} else {{
      cur = await sha256Hex("openfour-merkle-node-v1:" + step.hash + ":" + cur);
    }}
  }}
  const merkleMatch = cur === row.merkle_root;
  const allOk = commitMatch && merkleMatch;

  stEl.className = "badge " + (allOk ? "ok" : "bad");
  stEl.textContent = allOk
    ? "BROWSER WEBCRYPTO PASS: Commitment Preimage + Merkle Inclusion Proof Verified"
    : "BROWSER WEBCRYPTO FAIL";
  outEl.textContent = JSON.stringify({{
    bidder_ephemeral: row.bidder_ephemeral,
    expected_commitment: row.commitment_hash,
    recomputed_commitment: recomputedCommit,
    commitment_match: commitMatch,
    expected_merkle_root: row.merkle_root,
    recomputed_merkle_root: cur,
    merkle_proof_steps: row.merkle_proof.length,
    merkle_match: merkleMatch
  }}, null, 2);
}}

if (RECEIPT_ROWS.length > 0) {{
  loadVerifier(RECEIPT_ROWS[0].commitment_hash);
}}
</script>
</body>
</html>
"""


def render_proof_html(receipt: dict[str, Any], verification: dict[str, Any]) -> str:
    """Render docs/proof.html with the public commitment log, Ed25519 signature, and BSC anchor."""
    body = receipt.get("settlement_body", {})
    commits = receipt.get("public_commitments", [])
    commit_rows = "\n".join(
        f"<tr><td>{c.get('commit_block')}</td><td><code>{_esc(c.get('bidder_ephemeral'))}</code></td>"
        f"<td><code>{_esc(c.get('nullifier'))}</code></td><td><code>{_esc(c.get('commitment_hash'))}</code></td>"
        f"<td>{_esc(c.get('tier'))}</td></tr>"
        for c in commits
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <link rel="icon" href="data:," />
  <title>OpenFour Sealed Launch — Cryptographic Audit Receipt</title>
  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0b0f14; color: #e6edf3; padding: 28px 20px; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; }}
    a {{ color: #f0b90b; }}
    table {{ width: 100%; border-collapse: collapse; background: #121922; border: 1px solid #233042; margin: 16px 0 28px; font-size: 0.85rem; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid #233042; text-align: left; word-break: break-all; }}
    th {{ background: #161f2b; color: #8b9bb0; }}
    pre {{ background: #121922; border: 1px solid #233042; padding: 14px; border-radius: 10px; overflow-x: auto; font-size: 0.82rem; }}
    code {{ background: #182230; padding: 2px 5px; border-radius: 4px; }}
  </style>
</head>
<body>
<div class="wrap">
  <p><a href="index.html">← Back to Interactive Simulator &amp; Verifier</a></p>
  <h1>Cryptographic Settlement &amp; Public Commit Log Proof</h1>
  <p>Notice that the <strong>Public Commit Log</strong> below contains <strong>zero</strong> bid amounts, <strong>zero</strong> max prices, and <strong>zero</strong> main wallet addresses—only salted SHA-256 commitments, unlinkable nullifiers, and ephemeral keys.</p>
  <table>
    <thead><tr><th>Commit Block</th><th>Ephemeral Bidder</th><th>Unlinkable Nullifier</th><th>Sealed Commitment (SHA-256)</th><th>Tier</th></tr></thead>
    <tbody>{commit_rows}</tbody>
  </table>
  <h2>Verification Summary</h2>
  <pre>{_esc(json.dumps(verification, indent=2))}</pre>
  <h2>Signed Settlement Manifest &amp; Ed25519 Signature</h2>
  <p><strong>Manifest SHA-256:</strong> <code>{_esc(receipt.get('manifest_sha256'))}</code></p>
  <p><strong>Ed25519 Signature:</strong> <code>{_esc(receipt.get('auditor_signature_hex'))}</code></p>
  <pre>{_esc(json.dumps(body, indent=2))}</pre>
</div>
</body>
</html>
"""
