"""Read-only BNB Smart Chain JSON-RPC block anchor (zero keys, zero gas, clearly labelled)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

BSC_MAINNET_RPCS = [
    "https://bsc-dataseed.binance.org",
    "https://bsc-rpc.publicnode.com",
]
BSC_TESTNET_RPCS = [
    "https://data-seed-prebsc-1-s1.binance.org:8545",
    "https://bsc-testnet-rpc.publicnode.com",
]


def _rpc_call(rpc_url: str, method: str, params: list[Any], timeout: float = 8.0) -> Any:
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
    req = urllib.request.Request(
        rpc_url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "openfour-sealed-launch/0.1"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "error" in data and data["error"] is not None:
        raise RuntimeError(f"RPC error from {rpc_url} ({method}): {data['error']}")
    return data.get("result")


def fetch_bsc_readonly_anchor(
    *,
    network: str = "bsc-mainnet",
    rpc_urls: list[str] | None = None,
    timeout: float = 8.0,
) -> dict[str, Any]:
    """Fetch a read-only live BSC block hash and gas snapshot to anchor simulated launch receipts."""
    candidates = rpc_urls or (BSC_MAINNET_RPCS if network == "bsc-mainnet" else BSC_TESTNET_RPCS)
    last_err = ""
    for url in candidates:
        try:
            chain_id_hex = str(_rpc_call(url, "eth_chainId", [], timeout=timeout))
            block_num_hex = str(_rpc_call(url, "eth_blockNumber", [], timeout=timeout))
            gas_price_hex = str(_rpc_call(url, "eth_gasPrice", [], timeout=timeout))
            block_obj = _rpc_call(url, "eth_getBlockByNumber", [block_num_hex, False], timeout=timeout) or {}
            block_num = int(block_num_hex, 16)
            return {
                "anchor_mode": "LIVE_BSC_READONLY_ANCHOR",
                "simulated": False,
                "network": network,
                "rpc_url": url,
                "chain_id": int(chain_id_hex, 16),
                "chain_id_hex": chain_id_hex,
                "block_number": block_num,
                "block_hash": str(block_obj.get("hash") or ""),
                "block_timestamp": int(str(block_obj.get("timestamp") or "0x0"), 16),
                "gas_price_wei": int(gas_price_hex, 16),
                "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as exc:
            last_err = str(exc)
            continue
    raise RuntimeError(f"All BSC read-only RPC endpoints failed ({network}): {last_err}")


def offline_synthetic_anchor(network: str = "bsc-testnet-sim") -> dict[str, Any]:
    """Return a clearly labelled deterministic offline anchor when --online is not requested."""
    return {
        "anchor_mode": "OFFLINE_SYNTHETIC_ANCHOR",
        "simulated": True,
        "network": network,
        "rpc_url": "offline://synthetic-anchor",
        "chain_id": 97,
        "chain_id_hex": "0x61",
        "block_number": 46_000_000,
        "block_hash": "0x" + "4f" * 32,
        "block_timestamp": 1_797_500_000,
        "gas_price_wei": 50_000_000,
        "fetched_utc": "2026-12-17T00:00:00Z",
    }
