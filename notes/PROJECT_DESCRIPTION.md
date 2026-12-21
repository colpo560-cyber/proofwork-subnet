# Proofwork — project description (submission)

**Tagline:** A Bittensor subnet where miners compete to produce *verified* labor-market
intelligence, scored against objective truth — the live source and real hiring outcomes.
Maneki runs on it first.

**One-liner:** Proof-of-posting for the job market: nothing is taken on trust — every job and
every hiring outcome is proven at the source.

---

## Description

Hiring is drowning in noise. AI turned applying into one-click spam — applications per job went
from ~115 (2022) to ~244 (2025), and a large share of online postings are "ghost jobs" that no
longer exist. The scarce thing isn't *more* data; it's **trust**: is this job real, is this
candidate real, will this match actually work?

**Proofwork makes trust the product.** It's a decentralized network (a Bittensor subnet,
netuid 732) where independent miners compete to do two jobs, and get paid only when an automatic
check **proves** they were right:

1. **Find real jobs** — miners discover postings; validators re-open each one at its **live
   source URL**. A fake or expired job scores zero. Verify-at-source is objective and ungameable.
2. **Rank candidates** — miners rank who fits; validators wait to see who actually got the
   interview/offer and reward the rankings that matched reality. This only works because we own
   the flow: an ATS captures the outcomes that become the answer key.

**No one owns the source list.** Anyone can run a miner; each submits the companies it discovered
by *its own* method — slugifying names, crawling careers pages, funding feeds, X/LinkedIn signals
— and the protocol **verifies before admitting** (the board resolves, its jobs verify at source,
it's actively hiring, and it's new). Coverage is the **union** of what every miner brings; it
grows because miners submit, not because anyone maintains a feed. The protocol is **open to any
source**: Greenhouse, Lever, Ashby, Workday, SmartRecruiters and 19+ ATSes, plus company careers
pages and social signals — the single invariant is verify-at-source on the resulting URL.

This is the opposite of the AI auto-apply flood: fewer, verified, better-ranked results —
quality by construction, with value on the employer side instead of more noise.

## What's live today

- Subnet live on Bittensor **testnet (netuid 732)**. **Two miners compete** (honest vs cheater):
  the validator verifies at source, scores the incentive mechanism, and **commits differentiated
  weights on-chain** — honest 100%, cheater 0%.
- A **FastAPI Gateway** exposes the engine as a plain HTTP API (consumers never touch a blockchain).
- A **candidate app** (verified-live job feed + proactive match) and an **employer ATS**
  (anti-flood shortlist) run on **real verified job data**.
- The **apply → outcome loop** uses a real relay inbox; outcomes are classified from the real reply.
- A decentralized **coverage network**: miners submit from any method; verification admits + credits
  the first finder; fabricated submissions earn zero.

## First client

**Maneki** (maneki.work) — a live Web3 job board — is Proofwork's first client / integration (the
consumer that wears the engine). Other job boards and agents plug in via the same API.

## Honesty & eligibility

Maneki pre-exists and is **only the consumer** — **all code in this repository is new**, built
during the hackathon (the git history begins here). Demos use **disclosed-synthetic** candidate
data and public ATS APIs; hiring outcomes are labeled where simulated. Not a previously-awarded
project.
