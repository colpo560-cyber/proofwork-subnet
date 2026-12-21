"""The decentralized coverage network: many miners SUBMIT, the protocol VERIFIES.

Three independent miners, each with its OWN discovery method, submit companies. Verification at
admission admits only real + active + NOVEL boards, credited to the first finder. The network's
coverage is the UNION of what they bring — it grows because miners submit, not because anyone
configures a feed. The cheater submitting fake names earns nothing.

Run: PYTHONPATH=/app python /app/scripts/decentralized_discovery_demo.py
"""
import os
from pop.candidates import candidates_from_names
from pop.network import submit, coverage_summary, COVERAGE_PATH

# fresh network
try:
    os.remove(COVERAGE_PATH)
except OSError:
    pass

# Each miner uses a DIFFERENT method/source — here, different harvested name lists.
MINERS = {
    "miner-A (web3 infra crawl)": ["Phantom", "Alchemy", "Flashbots", "Lido", "Aave"],
    "miner-B (VC portfolio feed)": ["Polymarket", "Dune", "OpenSea", "Blockdaemon", "Phantom"],  # Phantom overlaps A
    "miner-C (spam/fake)":        ["Totally Fake Co", "Zzzqq Nonexistent", "Madeup Labs"],
}

for miner, names in MINERS.items():
    cands = candidates_from_names(names)
    admitted, rejected = submit(miner, cands)
    print(f"\n### {miner}: submitted {len(names)} companies ({len(cands)} probes)")
    for v in admitted:
        print(f"   + ADMITTED {v.ats}:{v.org} ({v.job_count} jobs, active {v.newest_age_days}d) — credited to this miner")
    dup = [v for v in rejected if v.resolves and not v.novel]
    for v in dup:
        print(f"   · {v.ats}:{v.org} already in the network (another miner found it first) — no credit")

print("\n==================  NETWORK COVERAGE  ==================")
s = coverage_summary()
print(f"total boards in the network: {s['boards']}  ({s['jobs_reachable']} jobs reachable)")
print("discovered by:")
for m, n in s["discovered_by"].items():
    print(f"   {n:2} boards  <-  {m}")
print("\nCoverage = the UNION of every miner's submissions. More miners / more methods -> bigger network.")
print("The cheater earned 0 (fake names never verify). No one owns the source; verification owns the truth.")
