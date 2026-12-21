# Architecture — FLOW + BRAIN

## The core idea

A recruiting system has two halves:

- **FLOW** — the pipeline a job and a candidate actually move through: posting → application →
  screening → interview → offer → hire. Whoever owns the flow sees the **outcomes**.
- **BRAIN** — the intelligence that decides *what to surface, to whom, in what order*:
  verification, matching, ranking, screening.

The insight behind this project:

> **The BRAIN can only be scored objectively if you own the FLOW.**
> A matching model is "good" iff the people it ranked high actually got hired. You only know
> that if the hiring outcome comes back to you. So we make the BRAIN a **Bittensor subnet**
> (a competitive market of models) and feed it ground truth from a **FLOW we own** (Maneki as
> an ATS). Subnet and ATS are symbiotic: the ATS is the *outcome factory* that makes the
> subnet's matching task objectively scorable.

## Why this is the opposite of the auto-apply flood

The market is drowning: applications per job went 115 → 244 (2022–2025), +412% since 2023, with
~22% of seekers using AI auto-apply bots. Employers responded with AI screeners and bot-scoring.
Adding another blast tool makes it worse. Our edge is **verification + outcome-scored quality**:
fewer, verified, better-ranked candidates — value on the *employer* side, not more noise. See
[`SUBNET.md`](SUBNET.md) for how verification and outcomes become miner incentives.

## How every component maps to a miner task

```
 CONSUMER SURFACE                 ENGINE (pop/)            SUBNET ROLE
 ─────────────────                ─────────────            ───────────
 candidate feed  index.html   →   extract + verify     →   TASK A miners (job data)
                                                            scored by: live source URL
 employer ATS    (consumer)    →  pipeline (funnel)     →   outcome capture surface
                                   match                 →   TASK B miners (ranking)
                                   apply + outcome       →   the OUTCOME LEDGER (ground truth)
                                   reward / weights      →   validator → SetWeights (netuid 732)
```

The employer dashboard is **not** a miner task — it is the surface that *generates* Task B's
ground truth (the employer clicking Interview/Reject). That recorded decision is the label the
validator uses to score competing matcher-miners.

## The 12 stages (the full ATS brain)

Each stage is, in principle, a scorable miner task. We have built S1, S5/S6, S11/S12 end to end;
the rest are roadmap (see [`ROADMAP.md`](ROADMAP.md)).

| # | Stage | Built? | Objective signal |
|---|-------|--------|------------------|
| S1 | Job integrity (verify-at-source, anti-ghost) | ✅ | source URL live |
| S2 | JD structuring (required skills from the posting) | partial (`match.required_skills`) | — |
| S3 | Candidate ingestion / talent network | roadmap | — |
| S4 | Candidate verification ("passport": GitHub/on-chain/DKIM) | roadmap (modeled as `verified` flag) | artifact resolves |
| S5 | Apply + relay (per-application alias) | ✅ | email delivered/received |
| S6 | Matching / ranking | ✅ (v0) | outcome AUC |
| S7 | Screening / knockout | roadmap | — |
| S8 | Assessment | roadmap | — |
| S9 | Interview scheduling | roadmap | — |
| S10 | Evaluation synthesis | roadmap | — |
| S11 | Outcome capture (read employer reply, classify) | ✅ | real reply text |
| S12 | Outcome attribution (score the brain) | ✅ | ledger → matcher signal |

## Hard rule (operational)

Production **maneki.work is off-limits**. Everything consumer-facing runs on `127.0.0.1` or a
dedicated test subdomain/domain. Candidate PII is never pulled from Maneki's production DB into
demos — demos use **disclosed-synthetic** candidates. Whether anything ever surfaces on prod is
a later, separate decision.
