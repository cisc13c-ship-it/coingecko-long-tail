"""Live smoke test — hits the real CoinGecko public API and Solana
public RPC (no keys). Run: python test_smoke.py

Checks:
  1. CoinGecko ping + SOL price return real numbers.
  2. Solana RPC returns a current slot on at least one endpoint.
  3. The full due-diligence pipeline runs on 'solana' and produces
     a report with hypotheses and traceable numbers.
"""

import sys

sys.path.insert(0, ".")

from agent.coingecko import CoinGeckoClient
from agent.solana import SolanaClient
from agent.due_diligence import run_due_diligence


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    return ok


def main():
    passed = 0
    total = 0

    cg = CoinGeckoClient()
    total += 1
    ping = cg.ping()
    passed += check("CoinGecko ping", ping.get("gecko_says") is not None, str(ping))

    total += 1
    price = cg._get("/simple/price", params={"ids": "solana", "vs_currencies": "usd"})
    sol_usd = (price or {}).get("solana", {}).get("usd")
    passed += check("CoinGecko SOL price", isinstance(sol_usd, (int, float)) and sol_usd > 0, f"SOL=${sol_usd}")

    total += 1
    sol = SolanaClient()
    slot = sol.get_slot()
    passed += check("Solana RPC slot", isinstance(slot, int) and slot > 400_000_000, f"slot={slot}")

    total += 1
    result = run_due_diligence("solana")
    m = result["market"]
    ok = (
        m["price_usd"] is not None
        and m["change_24h_pct"] is not None
        and len(m["hypotheses"]) >= 1
        and result["token"]["id"] == "solana"
    )
    passed += check(
        "Due-diligence pipeline (solana)",
        ok,
        f"price=${m['price_usd']} 24h={m['change_24h_pct']}% hypotheses={len(m['hypotheses'])}",
    )

    total += 1
    result_bonk = run_due_diligence("bonk")
    on_bonk = result_bonk["onchain"]
    ok = on_bonk.get("available") and on_bonk.get("total_supply") is not None
    passed += check(
        "Onchain supply (BONK mint)",
        ok,
        f"supply={on_bonk.get('total_supply')} top10={on_bonk.get('top10_share_pct')}% "
        f"holders_err={on_bonk.get('holders_error')}",
    )
    # Holders lookup is best-effort: public RPCs restrict
    # getTokenLargestAccounts, so it may degrade with a recorded error.
    total += 1
    ok = result_bonk["market"]["price_usd"] is not None and len(result_bonk["market"]["hypotheses"]) >= 1
    passed += check(
        "Due-diligence pipeline (bonk)",
        ok,
        f"price=${result_bonk['market']['price_usd']} 24h={result_bonk['market']['change_24h_pct']}% "
        f"hypotheses={len(result_bonk['market']['hypotheses'])}",
    )

    print(f"\n{passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
