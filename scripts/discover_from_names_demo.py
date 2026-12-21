"""Autonomous discovery from NAMES — the fix for 'it's still a hand-fed list'.

Takes company NAMES (abundant, harvestable), auto-generates ATS probe candidates, and runs the
discovery gates (resolves + jobs verify at source + actively hiring <= 90d + novel). No hand-picked
board slugs. Run: PYTHONPATH=/app python /app/scripts/discover_from_names_demo.py
"""
from pop.candidates import names_from_seed, candidates_from_names
from pop.discover import discover

names = names_from_seed()
candidates = candidates_from_names(names)
print(f"{len(names)} company NAMES -> {len(candidates)} ATS probe candidates (no slugs hand-written)\n")

# pretend we currently cover just one board, to show the rest get discovered
known = {("lever", "binance")}
verdicts = discover(candidates, known=known)

good = [v for v in verdicts if v.good]
print("=== DISCOVERED new active boards ===")
for v in sorted(good, key=lambda v: v.job_count, reverse=True):
    print(f"  + {v.ats}:{v.org:18} {v.job_count:3} jobs  active {v.newest_age_days}d  verify {v.verify_rate:.0%}")

resolved_bad = [v for v in verdicts if v.resolves and not v.good]
print(f"\n=== resolved but rejected ({len(resolved_bad)}) ===")
for v in resolved_bad:
    print(f"  - {v.ats}:{v.org:18} {v.reason}")

print(f"\nfrom {len(names)} names -> {len(good)} verified active boards discovered, "
      f"{len(candidates)-len(good)} candidates filtered out.")
print("names are infinite (any directory/funding feed/Getro) -> coverage is not capped by a hand list.")
