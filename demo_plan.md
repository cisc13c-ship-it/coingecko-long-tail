# 3-minute demo plan — Token Due Diligence Agent (CoinGecko Long Tail)

Format: screen recording of live terminal runs + voiceover. No slides,
no mockups, no conceptual video — the judges must see it run.
Total: 3:00 max. Record in one take per segment; cut, don't fake.

## 0:00–0:20 — Hook (20s)
- On screen: terminal, clean.
- Say: "Every token moves. Nobody tells you why. This agent answers
  'why did this token move?' with live numbers — market from CoinGecko,
  facts from Solana — and labels every conclusion as a hypothesis with
  its evidence."
- Type nothing yet; show the README one-liner.

## 0:20–1:10 — Run 1: SOL (50s)
- Run: `python -m agent.cli solana`
- Narrate the output as it appears: price $58.85, +4.79% in 24h after
  -16.44% in 7 days, volume 1.19x the 7-day average.
- Point at the diagnosis: "Rebound after weekly decline — a bounce
  inside a downtrend, not a confirmed reversal."
- Point at the honest line: SOL has no mint on CoinGecko, so the onchain
  section says "not available" instead of inventing one.

## 1:10–2:00 — Run 2: BONK, the onchain half (50s)
- Run: `python -m agent.cli bonk`
- Narrate: price $0.00000176, +3.65% in 24h, -14.96% in 7 days,
  24h volume $29.43M vs $29.44M 7-day average (1.0x — no volume story).
- Point at the onchain block: total supply 87,994,262,979,493 live from
  Solana RPC, recent transactions 10, latest tx seconds ago.
- Point at the honest line: holder concentration failed because public
  RPCs restrict that method — the report records the failure instead of
  inventing holders.

## 2:00–2:40 — How it works (40s)
- Show the code briefly: `agent/coingecko.py` (public API, no key, 429
  backoff), `agent/solana.py` (public RPC, read-only, primary + fallback),
  `agent/due_diligence.py` (resolve -> market -> onchain -> diagnose).
- Run: `python test_smoke.py` — 6/6 checks pass live.
- Say: "No key, no wallet, no account, no payment. Four CoinGecko calls
  per run. Every number traceable to CoinGecko or Solana."

## 2:40–3:00 — Close (20s)
- Show the repo + this README on screen.
- Say: "Token Due Diligence Agent — why did this token move, answered
  with live data. Built for the CoinGecko Long Tail track."
- End card: repo URL + "Data: CoinGecko".

## Recording checklist
- [ ] Fresh terminal, font large enough to read at 720p.
- [ ] Run both commands once before recording (warm the APIs, avoid a
      live 429 on camera).
- [ ] Voiceover in English (track language); captions optional.
- [ ] Export MP4/MOV H.264, upload to YouTube (unlisted is fine) or Loom.
- [ ] Link the video in the Superteam Earn submission + README.

## What is NOT in the video
- No simulated payments, no fake numbers, no slides-only pitch.
- No Analyst key on screen (the key is requested separately, before
  12 Dec 2026, and never committed).
