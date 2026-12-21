"""Autonomous source discovery + verification layer, on real ATS APIs.

Simulates a miner's discovery signal: a mix of real companies NOT in our seed list,
garbage slugs, an already-known board, and a couple of external guesses. The validator's
verification layer decides which are GOOD NEW boards (resolve + jobs verify at source + novel)
and rejects the rest, with a reason. This is how coverage grows without a hand-kept list.

Run: PYTHONPATH=/app python /app/scripts/discover_demo.py
"""
from pop.discover import discover

# Pretend we currently know only these three boards (the novelty baseline).
KNOWN = {("greenhouse", "gemini"), ("ashby", "uniswap"), ("lever", "binance")}

# A discovery signal (ats, org, region). In production these come from funding feeds,
# slug enumeration, crawls, VC talent networks — here a representative mix.
CANDIDATES = [
    # real companies NOT in the known set -> should be discovered as GOOD new boards
    ("ashby", "chainlink-labs", "us"),
    ("ashby", "ledger", "us"),
    ("lever", "coingecko", "us"),
    ("greenhouse", "brave", "us"),
    ("lever", "immutable", "us"),
    ("ashby", "zircuit", "us"),
    # already covered -> must be rejected as not novel
    ("ashby", "uniswap", "us"),
    # garbage slugs -> must be rejected (no live board)
    ("greenhouse", "totallyfakeorg-xyz", "us"),
    ("ashby", "nope-not-real-99", "us"),
    ("lever", "asdfqwer1234", "us"),
    # external guesses not in our 35 (from a "funding signal") -> whatever actually resolves
    ("greenhouse", "coinbase", "us"),
    ("lever", "kraken", "us"),
]

print("verifying %d candidate boards against the live ATS APIs…\n" % len(CANDIDATES))
verdicts = discover(CANDIDATES, known=KNOWN)

good = [v for v in verdicts if v.good]
unknown = [v for v in verdicts if not v.good and v.unverifiable and not v.resolves]
rejected = [v for v in verdicts if not v.good and v not in unknown]

print("=== DISCOVERED (good, new, verified) ===")
for v in good:
    print(f"  + {v.ats}:{v.org:16} {v.job_count:3} jobs  verify {v.verify_rate:.0%}  -> {v.reason}")
print(f"\n=== REJECTED ({len(rejected)}) ===")
for v in rejected:
    print(f"  - {v.ats}:{v.org:22} {v.reason}")
if unknown:
    print(f"\n=== UNKNOWN — retry next round ({len(unknown)}) ===")
    for v in unknown:
        print(f"  ? {v.ats}:{v.org:22} {v.reason}")

print(f"\nsummary: {len(good)} new boards added, {len(rejected)} rejected, {len(unknown)} to retry.")
print("each good board = a first-finder reward -> miners are paid to keep discovering.")
