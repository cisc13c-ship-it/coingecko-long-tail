# BUILD LOG — CoinGecko Long Tail agent

## Status: WORKING LOCALLY — 6/6 smoke checks pass (6 Dec 2026, 02:19 UTC)

## What exists (local only, nothing published)
- `agent/coingecko.py` — CoinGecko public client, no key, 429 backoff.
- `agent/solana.py` — Solana JSON-RPC, primary mainnet-beta + fallback
  publicnode, read-only, no key, no wallet.
- `agent/due_diligence.py` — resolve -> market -> onchain -> diagnose.
- `agent/cli.py` — `python -m agent.cli <token> [--json] [--out file]`.
- `test_smoke.py` — 6/6 PASS live (CoinGecko ping, SOL price, Solana
  slot, pipeline on solana, onchain supply on BONK, pipeline on bonk).
- `README.md` — install, "How CoinGecko API is used", "How Solana is
  used", layout, honest limits, attribution.
- `.env.example` — all optional, no real keys. `requirements.txt` — requests only.
- `demo_plan.md` — 3-minute demo script (segments, checklist).
- `evidence-solana.json` (sha256 3583aeeb...) — live SOL run.
- `evidence-bonk.json` (sha256 e15c5a9e...) — live BONK run.

## Live evidence (6 Dec 2026, real data, nothing invented)
- SOL: $58.85, +4.79% 24h, -16.44% 7d, vol 1.19x 7d avg -> "Rebound
  after weekly decline (hypothesis)".
- BONK: $0.00000176, +3.65% 24h, -14.96% 7d, vol 1.0x, supply
  87,994,262,979,493.45 onchain, 10 recent txs -> "Rebound..." + "Deep
  below ATH -96.98% (fact)".

## Known limits (verified, not assumed)
- SOL has no mint on CoinGecko (`platforms: {'': ''}`) -> onchain section
  honestly reports "not available".
- `getTokenLargestAccounts` is restricted on free public RPCs
  (mainnet-beta fails, publicnode HTTP 403) -> holder concentration is
  best-effort; the failure is recorded in the report, never faked.
- Solana public RPC timed out once (15s) then worked — transient.
- Ankr public RPC requires a key (403) — not used.

## What is MISSING for the submission (deadline 15 Dec 2026, 17:59 CST)
1. **Public GitHub repo** — create repo, push this folder, verify the
   README renders + the two required sections are present. (Adrian's
   step: the repo lives under his GitHub account; nothing pushed yet.)
2. **Analyst key** — request the free key before 12 Dec 2026, 17:59 CST
   via the Tally form. Adrian's step. Optional for the build, but it
   raises CoinGecko rate limits.
3. **Demo video (max 3 min)** — record per `demo_plan.md`, upload to
   YouTube/Loom/X. Not recorded yet.
4. **Superteam Earn submission** — live demo URL (or repo link) + repo +
   video + README sections + CoinGecko attribution. Not submitted.
5. **Solana wallet** — only needed to RECEIVE the USDC if it wins
   (1st $3,000 / 2nd $2,000 / 3rd $1,250). Not needed to enter. Adrian's
   step, before payout.
6. **Build in public on X** — the track asks to post progress tagging
   @coingecko_api and @superteam. Not started.

## Never done in this build
- No accounts created, no keys requested, no payments, no GitHub push,
  no submission, no simulated data, no invented numbers.
