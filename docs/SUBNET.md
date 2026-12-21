# Proofwork — subnet mechanism

**Proofwork** is a Bittensor subnet: **miners** produce work, **validators** score it and set on-chain **weights**,
emissions (TAO) flow to miners proportional to weight. A subnet is only as good as its scoring
signal — if scoring is subjective or gameable, emissions reward noise. Our design rests on two
**objective** signals.

- **Network:** Bittensor public **testnet**, **netuid 732**.
- **Stack:** evolved **bittensor v11.3.12** (no Synapse/axon/dendrite; MEV-Shield timelock
  commit-reveal on some extrinsics; post-quantum crypto; low-level `compose`/`submit_call`;
  Intents `bt.ServeAxon`/`bt.SetWeights`/`bt.CommitWeights`; signed HTTP via `bittensor.http_auth`).
- **Owner ss58:** `5FRi5R5skKHF7DPhbrxq6FnF2q3CWDL6XNJAyg334vU7gX6n`.

## Task A — Verify-at-source (job data)

- **Miner** scrapes career pages / ATS APIs and submits `Posting`s (`pop/extract.py`:
  Greenhouse, Lever, Ashby adapters; dedup by content hash).
- **Validator** takes a secret random sample and checks each posting against its **live source
  URL** (`pop/verify.py`): is it live, are the fields accurate, is it stale?
- **Reward** (`pop/reward.py`, PROPOSAL §5): `S = Σ[R_base·A·F·U] − ΣP` — accuracy A, freshness F
  (24h half-life), first-finder U (earliest `discovered_at`); penalties for dead/stale/malformed/
  self-duplicate.
- **Why it's strong:** ground truth is objective and *auto-revealing* — the validator doesn't
  judge taste, it checks whether a URL resolves to a live posting. Fabrication is punished
  automatically. This is the hackathon's 30%-weighted "incentive mechanism" criterion.

Proven: a real end-to-end run scraped live jobs → verified at source → scored (honest ≫ copycat ≫
fabricator), and the v11-native loop ran on netuid 732 (auth verified, scored real jobs,
**SetWeights succeeded on-chain**).

## Task B — Matching (ranking scored by outcomes)

- **Miner** receives a role + candidate pool and returns a **ranking**. Different miners = different
  models (skills-overlap, embeddings, LLM, …).
- **Validator** scores a ranking against **real outcomes** from the ATS outcome ledger using
  **AUC** = P(a real positive is ranked above a real negative), 1.0 perfect / 0.5 coin-flip.
- **Weights** reward skill above chance: `w_i ∝ max(0, AUC_i − 0.5)`, normalized.

Worked example (`scripts/miner_competition_demo.py`), 6 candidates, real outcomes:

```
MINER A (skills + VERIFIED audits)        AUC 0.778  ->  71.4% weight
MINER B (keyword-count, ignores verify)   AUC 0.611  ->  28.6% weight
```

Miner B ranks "Ivan P." (claims every skill, verified none) near the top and is **punished** by
the real outcome (rejected). This is the hinge: **Task A's verification feeds Task B's scoring** —
a matcher that trusts unverified claims loses. The two tasks are one machine.

## Why owning the flow is mandatory for Task B

There is no public "submit my application to any Greenhouse/Lever/Ashby job" API, auto-submit to
hosted ATSes is ToS-grey and actively defended, and the official standards (LinkedIn Apply
Connect, Indeed Job Sync) are **employer-side ingest**. So the only clean way to obtain hiring
outcomes at scale is to **be the ATS** (Maneki-as-ATS). Outcomes captured in the flow (S11/S12)
become Task B's labels. Email-apply is only an internal notification channel, never the employer
product (it would just dump the flood on the employer).

## Task A is already a live competition

Two miners run live on 732 and compete on job data: an **honest** miner (UID 1) serving real,
verifiable postings, and a **cheater** (UID 3, registered via `BurnedRegister`) that copies some
postings (late finder → U_DUP) and fabricates others (dead URLs → penalty). The validator
http_auth-queries both, verifies every posting at its source, scores with §5, and commits
differentiated weights on-chain:

```
UID 1 honest : score +2.667  (real 4/4, penalties 0.0)  ->  weight 100.0%
UID 3 cheater: score -3.733  (real 2/4, penalties 4.0)  ->  weight   0.0%
SetWeights([1,3], [1.0, 0.0]) => Success
```

See `scripts/run_v11_competition.py`. (Weights read back empty from plaintext storage — consistent
with the chain's commit-reveal on weights; the extrinsic itself succeeds.)

The next step is opening **Task B** (matching) the same way: competing matcher-miners scored by the
outcome ledger (AUC → weights) rather than one in-process model. `neurons/miner.py` /
`neurons/validator.py` are the v11-native entry points.
