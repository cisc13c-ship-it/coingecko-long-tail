"""Token due-diligence engine: "Why did this token move?"

Pipeline (all data live, nothing invented):
  1. Resolve the token: CoinGecko id (e.g. "solana") or a Solana mint
     address (base58, 32-44 chars) via /coins/solana/contract/{mint}.
  2. Market data from CoinGecko: price, 24h/7d/30d change, 24h volume,
     market cap, supply, ATH distance, 7d price + volume chart.
  3. Onchain data from Solana public RPC (read-only): token supply,
     top holders, recent transaction activity for the mint.
  4. Diagnosis: a small rule set that turns the numbers into named
     hypotheses. Every hypothesis carries the evidence that supports
     it and is labelled as a hypothesis, never as a proven cause.

Attribution: market numbers are CoinGecko data; onchain numbers are
Solana mainnet data. Every figure in the report is traceable to one
of those two sources.
"""

import re
from datetime import datetime, timezone

from .coingecko import CoinGeckoClient, CoinGeckoError
from .solana import SolanaClient, SolanaError

BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def _num(value, default=None):
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _pct(value):
    return None if value is None else round(value, 2)


def resolve_token(query, cg=None):
    """Return (coin_record, mint_or_None). Raises ValueError if not found."""
    cg = cg or CoinGeckoClient()
    query = (query or "").strip()
    if BASE58_RE.match(query):
        try:
            record = cg.coin_by_contract(query)
        except CoinGeckoError as exc:
            raise ValueError(f"No CoinGecko record for Solana mint {query}: {exc}")
        return record, query
    try:
        record = cg.coin(query.lower())
    except CoinGeckoError as exc:
        raise ValueError(f"No CoinGecko record for id '{query}': {exc}")
    mint = None
    platforms = (record or {}).get("platforms") or {}
    if isinstance(platforms, dict):
        mint = platforms.get("solana") or None
        if mint == "":
            mint = None
    return record, mint


def _volume_stats(chart):
    """7d chart -> (avg_daily_volume_usd, max_daily_volume_usd, days)."""
    volumes = (chart or {}).get("total_volumes") or []
    if not volumes:
        return None, None, 0
    daily = {}
    for ts_ms, vol in volumes:
        day = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).date().isoformat()
        daily[day] = max(daily.get(day, 0.0), float(vol))
    vals = list(daily.values())
    if not vals:
        return None, None, 0
    return sum(vals) / len(vals), max(vals), len(vals)


def _price_range_7d(chart):
    prices = (chart or {}).get("prices") or []
    if not prices:
        return None, None
    vals = [float(p) for _, p in prices]
    return min(vals), max(vals)


def _onchain(mint, sol=None):
    """Read-only onchain facts for a Solana mint. Returns {} on failure."""
    if not mint:
        return {"available": False, "reason": "No Solana mint for this token"}
    sol = sol or SolanaClient()
    out = {"available": True, "mint": mint}
    try:
        supply = sol.get_token_supply(mint)
        amount = supply.get("value", {})
        raw = _num(amount.get("amount"))
        decimals = amount.get("decimals")
        if raw is not None and decimals is not None:
            out["total_supply"] = raw / (10 ** int(decimals))
        out["supply_decimals"] = decimals
    except SolanaError as exc:
        out["supply_error"] = str(exc)
    try:
        holders = sol.get_token_largest_accounts(mint)
        accounts = (holders or {}).get("value") or []
        total = out.get("total_supply")
        top = []
        for acc in accounts[:10]:
            amt = acc.get("amount")
            dec = acc.get("decimals")
            if amt is None or dec is None:
                continue
            qty = float(amt) / (10 ** int(dec))
            share = (qty / total * 100) if total else None
            top.append(
                {
                    "address": acc.get("address"),
                    "amount": qty,
                    "share_pct": round(share, 2) if share is not None else None,
                }
            )
        out["top10_holders"] = top
        shares = [h["share_pct"] for h in top if h["share_pct"] is not None]
        out["top10_share_pct"] = round(sum(shares), 2) if shares else None
    except SolanaError as exc:
        out["holders_error"] = str(exc)
    try:
        sigs = sol.get_signatures_for_address(mint, limit=10)
        out["recent_tx_count"] = len(sigs or [])
        if sigs:
            out["latest_tx_time"] = (sigs[0] or {}).get("blockTime")
    except SolanaError as exc:
        out["activity_error"] = str(exc)
    return out


def _fmt_price(value):
    if value is None:
        return "n/a"
    av = abs(value)
    if av >= 1:
        return f"${value:,.2f}"
    if av >= 1e-8:
        return f"${value:.8f}".rstrip("0").rstrip(".")
    return f"${value:.2e}"


def diagnose(market, chart, onchain):
    """Turn numbers into labelled hypotheses with evidence."""
    md = (market or {}).get("market_data") or {}
    change_24h = _pct(_num(md.get("price_change_percentage_24h")))
    change_7d = _pct(_num(md.get("price_change_percentage_7d")))
    change_30d = _pct(_num(md.get("price_change_percentage_30d")))
    volume_24h = _num(md.get("total_volume", {}).get("usd"))
    avg_vol, _, days = _volume_stats(chart)
    vol_ratio = None
    if volume_24h is not None and avg_vol:
        vol_ratio = round(volume_24h / avg_vol, 2)
    low_7d, high_7d = _price_range_7d(chart)
    price = _num(md.get("current_price", {}).get("usd"))
    ath = _num(md.get("ath", {}).get("usd"))
    ath_distance = None
    if price is not None and ath:
        ath_distance = round((price / ath - 1) * 100, 2)

    hypotheses = []
    if vol_ratio is not None and vol_ratio >= 2.0 and (change_24h or 0) > 0:
        hypotheses.append(
            {
                "label": "Demand surge (hypothesis)",
                "evidence": f"24h volume ${volume_24h:,.0f} is {vol_ratio}x the 7d daily average "
                f"while price is up {change_24h}% in 24h.",
            }
        )
    if vol_ratio is not None and vol_ratio >= 2.0 and (change_24h or 0) < 0:
        hypotheses.append(
            {
                "label": "Sell-off (hypothesis)",
                "evidence": f"24h volume ${volume_24h:,.0f} is {vol_ratio}x the 7d daily average "
                f"while price is down {change_24h}% in 24h.",
            }
        )
    if vol_ratio is not None and vol_ratio < 0.5:
        hypotheses.append(
            {
                "label": "Thin volume (hypothesis)",
                "evidence": f"24h volume is only {vol_ratio}x the 7d daily average; "
                "small moves can look large on low volume.",
            }
        )
    if change_24h is not None and abs(change_24h) < 2.0 and (vol_ratio is None or vol_ratio < 2.0):
        hypotheses.append(
            {
                "label": "No visible catalyst (hypothesis)",
                "evidence": f"24h move is {change_24h}% on near-average volume; "
                "the move sits inside the normal 7d range.",
            }
        )
    top10 = (onchain or {}).get("top10_share_pct")
    if top10 is not None and top10 >= 50:
        hypotheses.append(
            {
                "label": "Whale concentration risk (fact + hypothesis)",
                "evidence": f"Top 10 holders control {top10}% of supply onchain; "
                "a single large holder can move the price.",
            }
        )
    if top10 is not None and top10 < 20:
        hypotheses.append(
            {
                "label": "Distributed holders (fact)",
                "evidence": f"Top 10 holders control only {top10}% of supply onchain.",
            }
        )
    if change_24h is not None and change_7d is not None and change_24h > 2.0 and change_7d < -5.0:
        hypotheses.append(
            {
                "label": "Rebound after weekly decline (hypothesis)",
                "evidence": f"Price is up {change_24h}% in 24h after falling {change_7d}% over 7d; "
                "a bounce inside a downtrend, not a confirmed reversal.",
            }
        )
    if change_24h is not None and change_7d is not None and change_24h < -2.0 and change_7d < -5.0:
        hypotheses.append(
            {
                "label": "Downtrend continues (hypothesis)",
                "evidence": f"Price is down {change_24h}% in 24h and {change_7d}% over 7d.",
            }
        )
    if vol_ratio is not None and 1.5 <= vol_ratio < 2.0 and (change_24h or 0) > 0:
        hypotheses.append(
            {
                "label": "Elevated volume with price up (hypothesis)",
                "evidence": f"24h volume is {vol_ratio}x the 7d daily average with price up {change_24h}%.",
            }
        )
    if ath_distance is not None and ath_distance <= -80:
        hypotheses.append(
            {
                "label": "Deep below all-time high (fact)",
                "evidence": f"Price is {ath_distance}% below its all-time high of {_fmt_price(ath)}.",
            }
        )
    if not hypotheses:
        hypotheses.append(
            {
                "label": "Inconclusive (hypothesis)",
                "evidence": "The live numbers do not point to a single driver; "
                "more data (news, exchange flows) would be needed.",
            }
        )
    return {
        "price_usd": price,
        "change_24h_pct": change_24h,
        "change_7d_pct": change_7d,
        "change_30d_pct": change_30d,
        "volume_24h_usd": volume_24h,
        "volume_7d_avg_daily_usd": round(avg_vol, 2) if avg_vol else None,
        "volume_ratio_vs_7d_avg": vol_ratio,
        "market_cap_usd": _num(md.get("market_cap", {}).get("usd")),
        "circulating_supply": _num(md.get("circulating_supply")),
        "total_supply_coingecko": _num(md.get("total_supply")),
        "price_7d_low_usd": low_7d,
        "price_7d_high_usd": high_7d,
        "ath_usd": ath,
        "ath_distance_pct": ath_distance,
        "chart_days": days,
        "hypotheses": hypotheses,
    }


def run_due_diligence(query, cg=None, sol=None):
    """Full pipeline. Returns a dict ready for JSON or the CLI report."""
    cg = cg or CoinGeckoClient()
    sol = sol or SolanaClient()
    record, mint = resolve_token(query, cg=cg)
    coin_id = record.get("id")
    name = record.get("name")
    symbol = (record.get("symbol") or "").upper()
    try:
        chart = cg.market_chart(coin_id, days=7)
    except CoinGeckoError:
        chart = {}
    onchain = _onchain(mint, sol=sol)
    analysis = diagnose(record, chart, onchain)
    return {
        "token": {"id": coin_id, "name": name, "symbol": symbol, "mint": mint},
        "sources": {
            "market": "CoinGecko public API (no key)",
            "onchain": "Solana public RPC (no key, read-only)",
        },
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "market": analysis,
        "onchain": onchain,
    }
