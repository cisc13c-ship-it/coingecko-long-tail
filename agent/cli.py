"""CLI: token due-diligence agent — "Why did this token move?"

Usage:
    python -m agent.cli solana
    python -m agent.cli <solana-mint-address>
    python -m agent.cli solana --json
    python -m agent.cli bonk --out report.json

All data is live: CoinGecko public API (no key) + Solana public RPC
(no key, read-only). Nothing is invented; if a source fails, the
report says so instead of guessing.
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from .due_diligence import run_due_diligence


def _fmt_usd(value):
    if value is None:
        return "n/a"
    av = abs(value)
    if av >= 1_000_000_000:
        return f"${value / 1e9:,.2f}B"
    if av >= 1_000_000:
        return f"${value / 1e6:,.2f}M"
    if av >= 1_000:
        return f"${value:,.2f}"
    if av >= 0.01:
        return f"${value:,.4f}"
    if av >= 1e-8:
        return f"${value:.8f}".rstrip("0").rstrip(".")
    return f"${value:.2e}"


def _fmt_pct(value):
    if value is None:
        return "n/a"
    return f"{value:+.2f}%"


def render_text(result):
    token = result["token"]
    m = result["market"]
    on = result["onchain"]
    lines = []
    lines.append(f"TOKEN DUE DILIGENCE — {token['name']} ({token['symbol']})")
    lines.append(f"CoinGecko id: {token['id']} | Mint: {token['mint'] or 'n/a (not an SPL token on CoinGecko)'}")
    lines.append(f"Checked at (UTC): {result['checked_at_utc']}")
    lines.append("")
    lines.append("MARKET (CoinGecko)")
    lines.append(f"  Price: {_fmt_usd(m['price_usd'])}")
    lines.append(f"  24h: {_fmt_pct(m['change_24h_pct'])} | 7d: {_fmt_pct(m['change_7d_pct'])} | 30d: {_fmt_pct(m['change_30d_pct'])}")
    lines.append(f"  24h volume: {_fmt_usd(m['volume_24h_usd'])} | 7d avg daily volume: {_fmt_usd(m['volume_7d_avg_daily_usd'])}")
    lines.append(f"  Volume vs 7d average: {m['volume_ratio_vs_7d_avg']}x" if m["volume_ratio_vs_7d_avg"] is not None else "  Volume vs 7d average: n/a")
    lines.append(f"  Market cap: {_fmt_usd(m['market_cap_usd'])}")
    lines.append(f"  7d range: {_fmt_usd(m['price_7d_low_usd'])} - {_fmt_usd(m['price_7d_high_usd'])}")
    lines.append(f"  ATH: {_fmt_usd(m['ath_usd'])} ({_fmt_pct(m['ath_distance_pct'])} from ATH)")
    lines.append("")
    lines.append("ONCHAIN (Solana mainnet, read-only)")
    if not on.get("available"):
        lines.append(f"  Not available: {on.get('reason')}")
    else:
        if on.get("total_supply") is not None:
            lines.append(f"  Total supply: {on['total_supply']:,.2f}")
        if on.get("top10_share_pct") is not None:
            lines.append(f"  Top 10 holders share: {on['top10_share_pct']}%")
            for h in (on.get("top10_holders") or [])[:5]:
                lines.append(f"    - {h['address'][:8]}...: {h['share_pct']}%")
        if on.get("recent_tx_count") is not None:
            lines.append(f"  Recent transactions (last 10 sigs): {on['recent_tx_count']}")
            if on.get("latest_tx_time"):
                ts = datetime.fromtimestamp(on["latest_tx_time"], tz=timezone.utc).isoformat()
                lines.append(f"  Latest tx (UTC): {ts}")
        for key in ("supply_error", "holders_error", "activity_error"):
            if on.get(key):
                err = str(on[key])
                lines.append(f"  {key}: {err[:160]}")
    lines.append("")
    lines.append("WHY DID IT MOVE? (hypotheses, with evidence)")
    for h in m["hypotheses"]:
        lines.append(f"  - {h['label']}")
        lines.append(f"    Evidence: {h['evidence']}")
    lines.append("")
    lines.append("Sources: market numbers = CoinGecko public API; onchain numbers = Solana public RPC.")
    lines.append("Attribution: price and market data by CoinGecko.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Token due-diligence agent (CoinGecko + Solana, no keys).")
    parser.add_argument("token", help="CoinGecko id (e.g. solana) or Solana mint address")
    parser.add_argument("--json", action="store_true", help="Print raw JSON instead of the text report")
    parser.add_argument("--out", help="Write JSON result to this file")
    args = parser.parse_args(argv)
    try:
        result = run_due_diligence(args.token)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - surface live-source failures plainly
        print(f"ERROR: live data source failed: {exc}", file=sys.stderr)
        return 1
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
        print(f"Wrote {args.out}")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
