# Token Due Diligence Agent

**CoinGecko Long Tail track — Superteam Earn (AI Agents with CoinGecko Data)**

A token due-diligence agent that answers one question with live data:
**"Why did this token move?"**

Give it a CoinGecko id (`solana`) or a Solana mint address and it returns
a report built from real market data and real onchain data — every number
traceable to its source, every conclusion labelled as a hypothesis with
its evidence. No number is invented.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: everything works without keys
python -m agent.cli solana
python -m agent.cli bonk --out report.json
python -m agent.cli DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
```

No account, no API key, no wallet, no payment. Python 3.10+.

## What it does

1. **Resolves the token** — CoinGecko id, or a Solana mint address via
   `/coins/solana/contract/{mint}`.
2. **Reads the market** — price, 24h/7d/30d change, 24h volume vs the
   7-day daily average, market cap, 7-day price range, distance from ATH.
3. **Reads the chain** — total supply, top-holder concentration and
   recent transaction activity for the mint, from Solana public RPC.
4. **Diagnoses** — a rule set turns the numbers into named hypotheses
   (demand surge, sell-off, rebound after decline, whale concentration
   risk, thin volume, no visible catalyst), each with the evidence that
   supports it. If the numbers point nowhere, it says "inconclusive"
   instead of guessing.

Example output (live, 6 Dec 2026):

```text
TOKEN DUE DILIGENCE — Solana (SOL)
  Price: $58.85 | 24h: +4.79% | 7d: -16.44% | 30d: -34.67%
  24h volume: $6.97B | 7d avg daily volume: $5.85B (1.19x)
  WHY DID IT MOVE? (hypotheses, with evidence)
  - Rebound after weekly decline (hypothesis)
    Evidence: Price is up 4.79% in 24h after falling -16.44% over 7d;
    a bounce inside a downtrend, not a confirmed reversal.
```

## How CoinGecko API is used

All market data comes from the **CoinGecko public API v3, with no key**
(`https://api.coingecko.com/api/v3`). Endpoints used:

- `GET /ping` — connectivity check.
- `GET /coins/{id}` — price, market cap, volume, supply, ATH, 24h/7d/30d
  changes, and the `platforms.solana` mint address.
- `GET /coins/solana/contract/{mint}` — resolves a Solana mint to its
  CoinGecko record.
- `GET /coins/{id}/market_chart?vs_currency=usd&days=7` — daily prices
  and total volumes (7-day average volume, 7-day price range).

CoinGecko data is the core of the product: every market figure in the
report comes from it, and the report attributes it ("price and market
data by CoinGecko"). Rate-limit policy: max ~4 calls per run, exponential
backoff on HTTP 429 honouring `Retry-After`. A free Analyst key (optional,
via `COINGECKO_API_KEY`) raises the limits; the agent works fully without it.

## How Solana is used

Onchain data comes from **Solana public JSON-RPC, with no key and no
wallet** — read-only calls only, nothing is ever signed or sent:

- Primary: `https://api.mainnet-beta.solana.com`
- Fallback: `https://solana-rpc.publicnode.com`

Methods used:

- `getTokenSupply` — total supply of the SPL mint.
- `getTokenLargestAccounts` — top holders and their share of supply
  (concentration risk). Best-effort: public RPCs restrict this method,
  so when it is blocked the report records the failure instead of
  inventing holders.
- `getSignaturesForAddress` — recent transaction activity for the mint.

Solana integration is significant: the onchain facts (supply, holder
concentration, activity) are a first-class half of every report, and the
CLI accepts raw mint addresses as input.

## Project layout

```text
agent/
  coingecko.py       CoinGecko public client (no key, 429 backoff)
  solana.py          Solana JSON-RPC client (primary + fallback, read-only)
  due_diligence.py   resolve -> market -> onchain -> diagnose
  cli.py             `python -m agent.cli <token> [--json] [--out file]`
test_smoke.py        live smoke test (6 checks, real APIs)
evidence-solana.json  live run output (SOL, 6 Dec 2026)
evidence-bonk.json    live run output (BONK, 6 Dec 2026)
demo_plan.md          3-minute demo script
```

## Tests

```bash
python test_smoke.py   # 6/6 checks pass (live APIs, no keys)
```

## Known limits (honest)

- SOL itself has no mint listed on CoinGecko, so its onchain section
  reports "not available" instead of faking one.
- `getTokenLargestAccounts` is restricted on free public RPCs; holder
  concentration is best-effort and degrades with a recorded error.
- The public CoinGecko tier is rate-limited; the agent stays under it
  with few calls + backoff. The free Analyst key (request before
  12 Dec 2026) removes that pressure.
- Hypotheses are hypotheses: the agent reports what the numbers support,
  never a proven cause.

## Attribution

Price and market data by CoinGecko. Onchain data from Solana mainnet.
Built during the CoinGecko Long Tail hackathon window (1–15 Dec 2026).
