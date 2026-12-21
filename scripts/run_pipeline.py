"""End-to-end LOCAL pipeline on REAL data — no chain needed.

Miner (real ATS scrape via pop.extract) -> validator (secret sample -> verify at the
LIVE source via pop.verify -> §5 score via pop.reward). Proves the whole
data + verification + scoring chain works on real postings. Needs network access.

    python scripts/run_pipeline.py
    python scripts/run_pipeline.py greenhouse:stripe lever:leverdemo ashby:ashby
"""
from __future__ import annotations

import sys

from pop.extract import fetch_postings, fetch_postings_cheater
from pop.sources import default_source_specs
from pop.verify import verify_posting
from pop.reward import build_verdicts, score_miner, compute_weights


def main(argv):
    sources = argv or default_source_specs()
    print("sources:", sources)

    honest = fetch_postings(sources, window_hours=168)
    print(f"\nhonest miner fetched {len(honest)} real postings")
    for p in honest[:5]:
        print(f"  - {p.company} | {p.title} | {p.location} | {p.source_url}")
    if not honest:
        print("  !! 0 fetched (network blocked here?). Run on your machine; "
              "use scripts/demo_scoring.py for an offline mechanism demo.")

    cheater = fetch_postings_cheater(sources, 168)
    submissions = {1: honest, 2: cheater}

    print("\nvalidator verifying at live source + scoring (§5)...")
    verdicts = build_verdicts(submissions, verify_posting, sample_fn=lambda x: x)
    scores = {uid: round(score_miner(v), 3) for uid, v in verdicts.items()}
    weights = {uid: round(w, 3) for uid, w in compute_weights(scores).items()}

    print("labels :", {1: "honest(real ATS)", 2: "fabricator"})
    print("scores :", scores)
    print("weights:", weights)


if __name__ == "__main__":
    main(sys.argv[1:])
