"""Solana JSON-RPC client — NO key, NO wallet required.

Primary endpoint: https://api.mainnet-beta.solana.com
Fallback:        https://solana-rpc.publicnode.com
Both are public, keyless endpoints. Every call is read-only:
getTokenSupply, getTokenLargestAccounts, getSignaturesForAddress.
Nothing is ever signed or sent.
"""

import os
import time

import requests

DEFAULT_PRIMARY = "https://api.mainnet-beta.solana.com"
DEFAULT_FALLBACK = "https://solana-rpc.publicnode.com"
TIMEOUT = 30
MAX_RETRIES = 2


class SolanaError(Exception):
    pass


class SolanaClient:
    def __init__(self, primary=None, fallback=None):
        self.endpoints = [
            primary or os.environ.get("SOLANA_RPC_URL") or DEFAULT_PRIMARY,
            fallback or os.environ.get("SOLANA_RPC_FALLBACK_URL") or DEFAULT_FALLBACK,
        ]
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def _call(self, method, params=None):
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}
        last_exc = None
        for url in self.endpoints:
            for attempt in range(MAX_RETRIES):
                try:
                    resp = self.session.post(url, json=payload, timeout=TIMEOUT)
                except requests.RequestException as exc:
                    last_exc = exc
                    time.sleep(2 ** attempt)
                    continue
                if resp.status_code != 200:
                    last_exc = SolanaError(f"{url} -> HTTP {resp.status_code}")
                    break
                body = resp.json()
                if "error" in body:
                    last_exc = SolanaError(f"{url} {method} -> {body['error']}")
                    break
                return body["result"]
        raise SolanaError(f"Solana {method} failed on all endpoints: {last_exc}")

    def get_slot(self):
        return self._call("getSlot")

    def get_token_supply(self, mint):
        """Total supply of an SPL token mint (raw amount + decimals)."""
        return self._call("getTokenSupply", [mint])

    def get_token_largest_accounts(self, mint, commitment="confirmed"):
        """Top 20 holders of an SPL token mint (address, amount, decimals)."""
        return self._call(
            "getTokenLargestAccounts", [mint, {"commitment": commitment}]
        )

    def get_signatures_for_address(self, address, limit=10):
        """Most recent transaction signatures for an address (activity gauge)."""
        return self._call(
            "getSignaturesForAddress", [address, {"limit": limit}]
        )
