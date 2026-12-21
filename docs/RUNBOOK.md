# Runbook

Windows PowerShell, from the repo root. The offline demos need only `httpx` + `pydantic`; the
live subnet and the neurons need the full stack (`requirements.txt`, incl. bittensor v11) + wallets.

## 1. Offline demos (no chain) — see the mechanism

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install httpx pydantic
$env:PYTHONPATH="$PWD"

# the incentive mechanism (Task A): honest >> copycat >> fabricator
.\.venv\Scripts\python.exe scripts\demo_scoring.py
# two matcher-miners judged by real outcomes (AUC -> weights)
.\.venv\Scripts\python.exe scripts\miner_competition_demo.py
# real scrape -> verify-at-source -> score, end to end
.\.venv\Scripts\python.exe scripts\run_pipeline.py
```

## 2. Discovery / coverage (no chain) — on real ATS APIs

```powershell
# a miner submits companies by name; the network verifies + credits the first finder
.\.venv\Scripts\python.exe scripts\decentralized_discovery_demo.py
# autonomous discovery from company NAMES (scalable input)
.\.venv\Scripts\python.exe scripts\discover_from_names_demo.py
# the board-level verification layer (resolves + jobs verify + active + novel)
.\.venv\Scripts\python.exe scripts\discover_demo.py
# find ATS URLs by crawling a careers page
.\.venv\Scripts\python.exe scripts\crawl_demo.py
# the protocol is open to any source (ATSes + careers + social)
.\.venv\Scripts\python.exe scripts\test_open_sources.py
# tag the feed into verticals
.\.venv\Scripts\python.exe scripts\show_categories.py
```

## 3. The live subnet (netuid 732)

Needs `requirements.txt` (bittensor v11) + wallets.
```powershell
python scripts\register_cheater.py       # register a second miner hotkey (BurnedRegister)
python scripts\run_v11_demo.py           # v11-native miner serve + validator query/score/SetWeights
python scripts\run_v11_competition.py    # TWO miners compete: honest 100% / cheater 0%, weights on-chain
```
Wallets/keys live under `wallet-backup/` (git-ignored — never commit). Local registration is
blocked by MEV-Shield on the dev images; use public testnet.

## 4. Always-on neurons (24/7)

Run the honest miner, the cheater miner, and the validator as long-running, auto-restarting
containers. See [`../deploy/README.md`](../deploy/README.md).
```bash
cd deploy
cp .env.example .env     # set POP_PUBLIC_IP + POP_VAL_HK (+ POP_DISCOVER_NAMES for discovery)
docker compose up -d --build
docker compose logs -f
```

## Environment

Copy `.env.example` → `.env`. The neurons read the wallet/netuid vars; the miner reads optional
`POP_SOURCES`, `POP_DISCOVER_NAMES`, `POP_MAX_AGE_DAYS`, `POP_SUBMIT`; the validator reads
`POP_REWARD_MODE`.
