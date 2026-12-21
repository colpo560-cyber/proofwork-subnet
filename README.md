# Proofwork — a source-verified labor-market subnet

**Proofwork** is a **Bittensor subnet** (testnet **netuid 732**): a decentralized, self-improving
engine for the job market. Miners compete to produce labor-market intelligence and get paid only
when a validator can **prove** they were right — against the **live source**, and real **hiring
outcomes**. Verification isn't the product; it's the **foundation**. On top of it the network maps
the market, discovers who's hiring, and learns who actually gets hired. Nothing is taken on trust.

> **One line:** a recruiting engine you can trust — because every job, every company and (soon)
> every match is proven at the source. Verify is step one; the payoff is a market map that grows
> itself and a matcher scored by who really got hired.

## Demo

A 40-second overview (AI-generated promo): [`media/proofwork-promo.mp4`](media/proofwork-promo.mp4)
— download to watch. For the mechanism running live, see [`docs/RUNBOOK.md`](docs/RUNBOOK.md).

---

## The miner's job: submit & verify

A miner **submits** the jobs and companies it discovered — by *any* method — and the protocol
**verifies** before rewarding. The single invariant is **verify-at-source**.

**Task A — Verify-at-source (job data).** Miners scrape postings; the validator re-opens a secret
random sample at its **live source URL**. A fake or expired job scores zero. Reward =
coverage · freshness (24h half-life) · first-finder, minus penalties for dead/stale/fabricated.
This is the objective, auto-revealing ground truth (`pop/verify.py`, `pop/reward.py`).

**Task B — Matching (scored by outcomes).** Miners rank candidates for a role; rankings are scored
by who actually got the interview/hire (AUC → weights). `scripts/miner_competition_demo.py` shows
two miners judged by reality.

## Coverage that grows itself

No one owns the source list. Anyone runs a miner; each **submits** companies it found by its own
method — slugifying names (`pop/candidates.py`), crawling careers pages (`pop/crawl.py`), funding
feeds, X/LinkedIn signals — and the protocol **verifies at admission** (`pop/network.py`): the
board resolves, its jobs verify at source, it's **actively hiring** (≤ 3 months), and it's **novel**.
Coverage is the **union** of what every miner brings; the **first finder** is credited; fabricated
submissions earn zero. Open to any source — Greenhouse, Lever, Ashby, Workday, SmartRecruiters and
19+ ATSes (`pop/ats.py`), company careers pages, and social signals.

---

## What's in here (the subnet)

```
pop/                 the engine (pure, testable Python)
  protocol.py        Posting schema
  extract.py         Task-A miner: scrape Greenhouse/Lever/Ashby/SmartRecruiters/Workday -> Postings
  verify.py          verify-at-source (the load-bearing primitive; transient-aware)
  reward.py          Task-A incentive mechanism (coverage/freshness/first-finder; §5)
  discover.py        board discovery + its verification layer (resolves + verify + active + novel)
  candidates.py      candidate generation from company NAMES (scalable input)
  crawl.py           a discovery method: find ATS URLs on careers pages
  network.py         the decentralized coverage registry (submit -> verify -> credit first-finder)
  ats.py             source-agnostic registry: 19+ ATSes + careers + social
  categorize.py      tag postings into verticals (web3/ai-ml/security/...)
  match.py           Task-B matcher v0 (skills + verified artifacts)
  sources.py         seed board list + id hashing
neurons/             miner_daemon.py / validator_daemon.py (always-on) + v11-native skeletons
deploy/              Dockerfile + docker-compose — run the neurons 24/7 (restart-always)
scripts/             runnable demos (see docs/RUNBOOK.md)
tests/               unit tests for the incentive mechanism
docs/                the documentation set (start below)
```

## Documentation

| Doc | What |
|-----|------|
| [`docs/SUBNET.md`](docs/SUBNET.md) | The mechanism: the two tasks, validator scoring (AUC), weights, netuid 732, v11 notes |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | FLOW + BRAIN, why owning the flow makes Task B scorable |
| [`docs/RUNBOOK.md`](docs/RUNBOOK.md) | How to run the neurons + the demos |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phases |
| [`docs/STATUS.md`](docs/STATUS.md) | **Honest** REAL vs SIMULATED vs ROADMAP table |

---

## Quick start

See the incentive mechanism, offline (no chain):
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install httpx pydantic
$env:PYTHONPATH="$PWD"
.\.venv\Scripts\python.exe scripts\miner_competition_demo.py   # two miners judged by real outcomes
.\.venv\Scripts\python.exe scripts\decentralized_discovery_demo.py  # miners submit, network verifies
```
Run the live subnet (needs the full stack / wallets) and the always-on neurons: see
[`docs/RUNBOOK.md`](docs/RUNBOOK.md).

## Status

Live on Bittensor testnet **netuid 732**: owner/miner/validator registered, and **two miners
compete** (honest vs cheater) — the validator verifies at source and commits differentiated
weights **on-chain** (honest 100% / cheater 0%). Discovery/coverage and the open-ATS adapters run
on real data. Full honesty breakdown in [`docs/STATUS.md`](docs/STATUS.md).

## Disclosure

Built for the **Bittensor Global Hackathon** — all code here is new work. **Maneki** (maneki.work),
an existing Web3 job board, is only the **first consumer** of this subnet (its candidate/employer
apps live in a separate presentation layer, not in this repo). Demos use disclosed-synthetic
candidate data and public ATS APIs. Not a previously-awarded project.
