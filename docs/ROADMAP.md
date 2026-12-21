# Roadmap

Hard rule across all phases: **prod maneki.work is off-limits**; consumer-facing pieces live on
`127.0.0.1` or a dedicated test subdomain. See [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Phase 0 — Engine + Gateway + UIs  ✅ DONE
- Subnet live on testnet netuid 732 (miner/validator, SetWeights on-chain).
- Engine `pop/`: extract · verify · reward · match · apply · pipeline.
- Gateway (FastAPI) wrapping it as HTTP; both consumer UIs on real verified job data.
- Apply→outcome loop **real** via AtomicMail relay; outcome classified from real email text.
- Matching-by-outcomes and the employer anti-flood funnel demonstrated.

## Phase 1 — Real supply, on a test domain
- **Real candidates:** anonymized export from Maneki → replaces the synthetic pool (read-only,
  no prod writes).
- **Employer onboarding:** a datore posts a job → receives a shortlist link (the real supply side
  that makes outcomes native). First test employer can be us.
- **Deploy** gateway + UIs on a test subdomain (`labs.maneki.work` / throwaway), not prod.
- Outcome from real employer replies flowing through the relay end to end.

## Phase 2 — The brain earns its keep
- `/match` → a **competitive market of matcher-miners** scored by the outcome ledger (AUC → weights),
  running on 732 as real neurons rather than one in-process model.
- `/candidates/verify` — the "passport" (GitHub / on-chain / DKIM artifact verification, S4).
- `/ghost-index` + `/companies/{slug}/hiring-report` — public, time-series anti-ghost analytics
  (SEO / traffic engine; accrues over time).

## Phase 3+ — The rest of the ATS brain
- Remaining stages as new endpoints + miner tasks: screening/knockout (S7), assessment (S8),
  scheduling (S9), evaluation synthesis (S10).
- Employer-side pipeline tooling (stages, collaboration), B2B pilots.
- Hardening: API auth + rate limiting, autonomous inbox reader (JMAP), monitoring.

## Phase 4 — Open the market / productize
- Sell as **API + "Apply with"**; other job boards integrate via the same Gateway.
- Official employer-side ingest where it helps (LinkedIn Apply Connect, Indeed Job Sync).
- Scale the miner set; incentive tuning; mainnet consideration.

## Hackathon cut
Submittable now: **Task A** (verify-at-source subnet, objectively scored, live on 732) + the
Gateway + the two UIs + the matching-by-outcomes demo as the "where this goes" story. The ATS/
outcome loop is the differentiator that makes the matching task legitimate.
