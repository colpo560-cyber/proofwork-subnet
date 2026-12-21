# Status — REAL vs SIMULATED vs ROADMAP

The anti-fuffa table. Nothing here is dressed up as more finished than it is.

## ✅ REAL (runs on real data / real infra, verified this build)
| Thing | Evidence |
|-------|----------|
| Subnet live on testnet netuid 732 | owner/miner/validator registered; v11-native loop; **SetWeights on-chain** |
| **Two miners compete live on 732** | honest (UID1) vs cheater (UID3, registered via BurnedRegister); validator verifies at source, scores §5, honest → weight 100% / cheater → 0%, `SetWeights([1,3])` succeeded on-chain (`scripts/run_v11_competition.py`) |
| Job discovery + verify-at-source | real Greenhouse/Lever/Ashby APIs; `/jobs/verified` returns live-verified Uniswap/Binance/Gemini roles |
| Matcher v0 | `/match` ranks a pool deterministically (skills-overlap + verified audits) |
| Apply + relay inbox | AtomicMail inbox `manekiapply@atomicmail.ai` registered; a real email was sent → delivered → read; plus-addressing routes + tags |
| Outcome classification | `/outcome/from_email` derives interview/offer/rejected from the real reply text (not injected) |
| Outcome ledger + matcher signal | `data/ledger.json`; `/ledger` computes calibration |
| Employer anti-flood funnel (consumer-side) | real dedup/anti-bot/verify/fit gates: 26 → 3 |
| Matching-by-outcomes scoring | `miner_competition_demo.py`: AUC vs outcomes → emission weights (A 71.4% / B 28.6%) |
| Gateway + both UIs | FastAPI on host venv, serving API + UIs same-origin |

## ⚠️ SIMULATED / DISCLOSED (logic real, inputs synthetic — labeled in the UI)
| Thing | Why | To make real |
|-------|-----|--------------|
| Candidate pool (Luca/Sofia/… + 20 bots) | we don't have 1000 real applicants; filtering/ranking logic is real | anon export from Maneki (Phase 1) |
| The test "employer reply" | sent from our own pearlci inbox to prove the pipe, not a real company | a real application to a real role (Phase 1) |
| Candidate `verified` / `bot` flags | set in the seed | real passport verification S4 (Phase 2) |

## 🔭 ROADMAP (not built)
- Competitive **matcher**-miners (Task B, scored by outcomes) running live on 732 — today Task-A
  miners (job data) already compete live; the Task-B matching market is still one in-process model.
- `/candidates/verify` passport, `/ghost-index`, `/companies/hiring-report`.
- Employer onboarding (post a job → shortlist), real candidate supply, test-subdomain deploy.
- API auth + rate limiting; autonomous JMAP inbox reader; stages S7–S10.

## Known honest caveats
- A real **hiring outcome** requires a real employer replying to a real application — it cannot be
  conjured on demand; it takes a real application + days.
- No candidate-side auto-submit to hosted ATSes (no public API, ToS-grey, actively defended) — by
  design we own the flow instead (Maneki-as-ATS). See [`SUBNET.md`](SUBNET.md).
- Ghost Index needs time-series re-observation that only accrues once the crawler runs over time.
