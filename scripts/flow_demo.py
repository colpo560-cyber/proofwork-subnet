"""End-to-end FLOW demo on REAL Zircuit jobs + a (synthetic) talent network.

Honesty labels printed inline:
  [REAL]       live Zircuit jobs, verified at source (pop.extract + pop.verify)
  [REAL v0]    the match is a real skills-overlap computation (not an LLM brain yet)
  [SYNTHETIC]  candidate pool (no access to Maneki's prod DB — same schema, swap in real)
  [SIMULATED]  outcome/hire + response stats (need real email round-trips + weeks)

Run:  PYTHONPATH=/app python /app/scripts/flow_demo.py
"""
from __future__ import annotations

from pop.extract import fetch_postings
from pop.verify import verify_posting

# ---------- [SYNTHETIC] the talent network (stand-in for Maneki's DB) ----------
CANDIDATES = [
    {"name": "Luca R.",   "skills": {"solidity", "evm", "audit", "security", "foundry"}, "verified_audits": 3},
    {"name": "Mara T.",   "skills": {"solidity", "evm", "defi", "typescript"},            "verified_audits": 1},
    {"name": "Deniz K.",  "skills": {"rust", "zk", "cryptography", "golang"},             "verified_audits": 0},
    {"name": "Sofia L.",  "skills": {"solidity", "security", "audit", "vyper"},           "verified_audits": 2},
    {"name": "Tom B.",    "skills": {"react", "typescript", "frontend"},                   "verified_audits": 0},
    {"name": "Ivan P.",   "skills": {"python", "ml", "data", "backend"},                   "verified_audits": 0},
]

# crude role->required-skills heuristic (prod: from full JD + stage S2)
def required_skills(title: str) -> set[str]:
    t = title.lower()
    req = set()
    if "smart contract" in t or "solidity" in t or "protocol" in t:
        req |= {"solidity", "evm", "audit", "security"}
    if "rust" in t: req |= {"rust"}
    if "security" in t or "audit" in t: req |= {"audit", "security"}
    if "frontend" in t or "react" in t: req |= {"react", "typescript", "frontend"}
    if "backend" in t or "infrastructure" in t: req |= {"backend"}
    if not req: req = {"engineering"}
    return req


def match_score(cand, req: set[str]) -> int:
    if not req:
        return 0
    overlap = len(cand["skills"] & req) / len(req)         # skills fit
    audit_bonus = min(cand["verified_audits"], 3) / 3.0     # verified work (S4)
    return round(100 * (0.7 * overlap + 0.3 * audit_bonus))


def main():
    print("=" * 70)
    print("① [REAL] Fetch + verify a live crypto smart-contract role at source")
    print("=" * 70)
    BOARDS = ["ashby:zircuit", "ashby:chainlink-labs", "ashby:uniswap", "ashby:injective",
              "ashby:eigen-labs", "ashby:matter-labs", "lever:celestia", "lever:binance"]
    KW = ("smart contract", "solidity", "protocol engineer", "security engineer",
          "blockchain engineer", "contract engineer", "evm")
    role = None; company = None; pool_size = 0
    for b in BOARDS:
        jobs = fetch_postings([b], 168)
        if not jobs:
            continue
        hit = next((j for j in jobs if any(k in j.title.lower() for k in KW)), None)
        if hit:
            role, company, pool_size = hit, b.split(":")[1], len(jobs)
            break
        if role is None:  # fallback: remember first board with any eng role
            eng = next((j for j in jobs if "engineer" in j.title.lower()), None)
            if eng:
                role, company, pool_size = eng, b.split(":")[1], len(jobs)
    if role is None:
        print("  (no live smart-contract/eng role on the probed boards right now)"); return
    rv = verify_posting(role)
    print(f"  {company} is hiring: {pool_size} live roles")
    print(f"  -> ROLE: {role.title}  |  {role.location}")
    print(f"  -> source: {role.source_url}")
    print(f"  -> VERIFIED at source: live={rv.is_live}  accuracy={rv.accuracy:.2f}  [REAL]")

    req = required_skills(role.title)
    print(f"\n② [REAL v0] Match this role against the talent network  (required: {sorted(req)})")
    print("   [SYNTHETIC candidate pool — swap in Maneki's DB, same code]")
    ranked = sorted(CANDIDATES, key=lambda c: match_score(c, req), reverse=True)
    for i, c in enumerate(ranked, 1):
        s = match_score(c, req)
        tag = "  <- top match" if i == 1 else ""
        print(f"   #{i}  {c['name']:<9} match {s}%   skills={sorted(c['skills'] & req)} audits={c['verified_audits']}{tag}")

    top = ranked[0]
    print(f"\n③ [notification to {top['name']}]  (S1 verified + S6 match + S12 stat)")
    print(f"   NEW VERIFIED-LIVE role @ {company} — {match_score(top, req)}% match.")
    print(f"      {company} responds to ~40% of applicants in ~5 days  [SIMULATED stat].")

    print(f"\n④ [Apply with Maneki]  alias = {top['name'].split()[0].lower()}+{company}@inbox.maneki.work")
    print(f"   tailored draft highlights: {sorted(top['skills'] & req)}  [REAL v0 — template]")

    print(f"\n⑤ [{company} employer view] pre-matched shortlist from the network (no 400-CV pile):")
    for c in ranked[:5]:
        print(f"   - {c['name']:<9} {match_score(c, req)}%  (verified audits: {c['verified_audits']})")

    print("\n⑥⑦ [SIMULATED] outcome loop:")
    print(f"   day+4: {company} -> '{top['name']}' interview invite (DKIM from ashbyhq.com)")
    print(f"          => matcher that ranked {top['name']} #1 gets rewarded (its ranking worked)")
    print(f"   week+6: hired => strongest signal; {top['name']}'s passport += 'hired @ {company}'")
    print("\n(REAL: jobs+verify. REAL v0: match. SYNTHETIC: candidates. SIMULATED: outcome.)")


if __name__ == "__main__":
    main()
