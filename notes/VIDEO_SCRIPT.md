# Proofwork — demo video script (~2:30)

**Format:** screen recording + voiceover. Keep it fast. Every claim is shown on screen.
**Prep before recording:**
- Serve the site: `.venv\Scripts\python -m http.server 8080 --directory demo-site` → open `http://127.0.0.1:8080/`
- Have terminals ready to run: `scripts/run_v11_competition.py` (live, on 732) and
  `scripts/decentralized_discovery_demo.py` (discovery). Or use the running `deploy/` stack logs.
- Open the miner status page `http://localhost:9000/` (if the compose stack is up).
- Optional: netuid 732 on a testnet explorer / taostats in a tab.

---

### 0:00–0:15 — HOOK (problem)
**On screen:** the landing hero (the "244 / +412% / 22%" problem stats scrolling).
**VO:** "Hiring is drowning in noise. AI turned applying into one-click spam — 244 applications per
job, and half the postings online are ghost jobs that no longer exist. The scarce thing isn't more
data. It's trust."

### 0:15–0:35 — WHAT IT IS
**On screen:** scroll to "proof-of-posting" hero + the animated miner illo.
**VO:** "Proofwork is a Bittensor subnet that makes trust the product. Miners compete to produce
labor-market intelligence, and get paid only when a validator can prove they were right — by
re-checking the live source. Nothing is taken on trust. It's live on testnet, netuid 732."

### 0:35–1:15 — THE MECHANISM, LIVE (the 30% criterion)
**On screen:** run `python scripts/run_v11_competition.py` in a terminal. Let the scoreboard print.
**VO:** "Here's the incentive mechanism running on-chain. Two miners compete: an honest one that
serves real jobs, and a cheater that fabricates them. The validator re-opens every posting at its
live source URL — a fake job scores zero. It scores both and commits weights on-chain."
**On screen (highlight the output):**
`UID 1 honest  +2.67 -> 100%` · `UID 3 cheater -3.73 -> 0%` · `SetWeights -> Success`
**VO:** "Honest wins a hundred percent of the weight. The cheater earns nothing. Fabrication is
punished automatically — that's the ungameable core."

### 1:15–1:55 — COVERAGE THAT GROWS ITSELF (the insight)
**On screen:** run `python scripts/decentralized_discovery_demo.py`. Show the ADMITTED lines.
**VO:** "But here's the real idea. No one owns the source list. Anyone runs a miner, and each one
submits companies it discovered by its own method — names, careers-page crawls, funding feeds,
even X or LinkedIn signals. The protocol verifies before admitting: the board resolves, its jobs
verify at the source, it's actively hiring, and it's new."
**On screen (highlight):** two honest miners ADMIT polymarket, phantom, alchemy… ; the cheater's
fakes earn zero; "network coverage = union".
**VO:** "Coverage is the union of what every miner brings — it grows because miners submit, not
because anyone maintains a feed. And it's open to any source: nineteen-plus ATSes, including
Workday and SmartRecruiters, careers pages, and social. Verification keeps it all honest."

### 1:55–2:15 — THE PRODUCT / FIRST CLIENT
**On screen:** open `/candidate.html` (verified feed + match), then `/employer.html` (26 → 3 funnel).
**VO:** "Consumers call a plain API. Maneki — a live Web3 job board — is the first client: a
verified-live job feed, and an employer view that turns a thousand applications into a short,
verified shortlist. Value on the employer side, not more noise."

### 2:15–2:30 — CLOSE
**On screen:** back to the landing "Status" / honesty section; then the GitHub repo.
**VO:** "Proofwork is live on netuid 732 today, with the incentive mechanism committing weights
on-chain. It's the opposite of the auto-apply flood: fewer, verified, better results — a
recruiting brain that proves its own work. The code's open at github.com/colpo560-cyber/proofwork-subnet.
Thanks for watching."

---

**Tips**
- Keep terminals large-font and clear the screen before each run.
- If a live run is slow/rate-limited, pre-run it once and record the second (warm) run, or
  screen-record the `deploy/` compose logs where it already prints the scoreboard.
- Caption every on-screen number briefly (100% / 0% / coverage N) so it lands without pausing.
- Honesty: if you show the candidate pool, say "disclosed-synthetic" once — it builds trust.
