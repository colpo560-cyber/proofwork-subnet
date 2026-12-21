"""Make 'matching = competing miners scored by outcomes' tangible.

Two miners rank the SAME candidates with DIFFERENT models. The validator scores each
ranking against REAL OUTCOMES from the ATS (who actually got an interview/offer vs
rejected) using AUC = P(a real positive is ranked above a real negative). 1.0 perfect,
0.5 coin-flip. Emission weight flows to the better miner. This is what validator.py does
on-chain (then SetWeights). Candidates are disclosed-synthetic; the mechanism is real.
"""
from __future__ import annotations

from itertools import product

from pop.match import required_skills, match_score

JOB = "Senior Smart Contract Engineer"
REQ = required_skills(JOB)

# Ground truth: candidates + what REALLY happened (the ATS outcome ledger).
CANDS = [
    {"name": "Luca R.",  "skills": ["solidity", "evm", "audit", "security"], "verified_audits": 3, "outcome": "offer"},
    {"name": "Sofia L.", "skills": ["solidity", "security", "audit"],        "verified_audits": 2, "outcome": "interview"},
    {"name": "Nate W.",  "skills": ["solidity"],                             "verified_audits": 0, "outcome": "interview"},
    {"name": "Ivan P.",  "skills": ["solidity", "evm", "audit", "security"], "verified_audits": 0, "outcome": "rejected"},   # claims everything, verified NOTHING
    {"name": "Mara T.",  "skills": ["solidity", "evm"],                      "verified_audits": 1, "outcome": "rejected"},
    {"name": "Tom B.",   "skills": ["java", "spring"],                       "verified_audits": 0, "outcome": "rejected"},
]
POSITIVE = {"offer", "interview", "hired"}


# --- two competing miners (different ranking models) ---
def miner_skills_verified(c):          # MINER A: skills-overlap + VERIFIED audits (pop.match)
    return match_score(c, REQ)

def miner_keyword_count(c):            # MINER B: counts matching keywords, ignores verification
    return len(set(c["skills"]) & REQ)


def rank(miner):
    return sorted(CANDS, key=miner, reverse=True)

def auc_vs_outcomes(miner):
    """P(real positive scored above real negative); ties = 0.5."""
    pos = [c for c in CANDS if c["outcome"] in POSITIVE]
    neg = [c for c in CANDS if c["outcome"] not in POSITIVE]
    wins = 0.0
    for p, n in product(pos, neg):
        sp, sn = miner(p), miner(n)
        wins += 1.0 if sp > sn else 0.5 if sp == sn else 0.0
    return wins / (len(pos) * len(neg))


def show(name, miner):
    order = " > ".join(f"{c['name']}({miner(c)})" for c in rank(miner))
    a = auc_vs_outcomes(miner)
    print(f"\n{name}\n  ranking: {order}\n  AUC vs real outcomes: {a:.3f}")
    return a


print(f"JOB: {JOB}   required skills: {sorted(REQ)}")
print("GROUND TRUTH (ATS outcome ledger):")
for c in CANDS:
    tag = "positive" if c["outcome"] in POSITIVE else "negative"
    print(f"  {c['name']:9} {c['outcome']:10} ({tag})   verified_audits={c['verified_audits']}")

a = show("MINER A  (skills-overlap + VERIFIED audits)", miner_skills_verified)
b = show("MINER B  (keyword-count, ignores verification)", miner_keyword_count)

# validator -> emission weights (reward skill above coin-flip)
ea, eb = max(0.0, a - 0.5), max(0.0, b - 0.5)
tot = (ea + eb) or 1.0
print("\nVALIDATOR -> emission weights (the better predictor wins TAO):")
print(f"  MINER A: {ea/tot*100:4.1f}%")
print(f"  MINER B: {eb/tot*100:4.1f}%")
print(f"\nWhy: Ivan P. claims every skill but verified NONE. Miner B (trusts claims) ranks him near the top")
print("and gets PUNISHED by the real outcome (rejected). Verify-at-source (Task A) is what feeds this.")
