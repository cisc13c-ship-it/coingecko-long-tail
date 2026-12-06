"""CoinGecko public API client — NO key required.

Uses the free public endpoints (https://api.coingecko.com/api/v3).
If COINGECKO_API_KEY is set in the environment it is sent as a demo
key header, but the agent works fully without it.

Rate-limit policy: at most ~4 calls per run, with exponential backoff
on HTTP 429 (honouring Retry-After when present).
"""

import os
import time

import requests

BASE_URL = "https://api.coingecko.com/api/v3"
MAX_RETRIES = 4
TIMEOUT = 20


class CoinGeckoError(Exception):
    pass


class CoinGeckoClient:
    def __init__(self, base_url=BASE_URL, api_key=None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY") or None
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def _get(self, path, params=None):
        url = f"{self.base_url}{path}"
        headers = {}
        if self.api_key:
            headers["x-cg-demo-api-key"] = self.api_key
        last_exc = None
        for attempt in range(MAX_RETRIES):
            try:
                resp = self.session.get(url, params=params or {}, headers=headers, timeout=TIMEOUT)
            except requests.RequestException as exc:
                last_exc = exc
                time.sleep(2 ** attempt)
                continue
            if resp.status_code == 429:
                wait = resp.headers.get("Retry-After")
                time.sleep(float(wait) if wait else 2 ** attempt * 5)
                continue
            if resp.status_code != 200:
                raise CoinGeckoError(f"CoinGecko {path} -> HTTP {resp.status_code}: {resp.text[:200]}")
            return resp.json()
        raise CoinGeckoError(f"CoinGecko {path} failed after {MAX_RETRIES} attempts: {last_exc}")

    def ping(self):
        return self._get("/ping")

    def coin(self, coin_id):
        """Full coin record incl. market_data and platforms (Solana mint)."""
        return self._get(
            f"/coins/{coin_id}",
            params={
                "localization": "false",
                "tickers": "false",
                "market_data": "true",
                "community_data": "false",
                "developer_data": "false",
                "sparkline": "false",
            },
        )

    def coin_by_contract(self, mint_address):
        """Resolve a Solana mint address to its CoinGecko coin record."""
        return self._get(f"/coins/solana/contract/{mint_address}")

    def market_chart(self, coin_id, days=7):
        """Daily prices + total volumes for the last `days` days."""
        return self._get(
            f"/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
        )

    def search(self, query):
        return self._get("/search", params={"query": query})
