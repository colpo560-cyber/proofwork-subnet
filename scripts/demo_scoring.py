"""Demo: prove the incentive mechanism rewards honesty and punishes gaming.

Runs the PROPOSAL §5 scoring on three miners WITHOUT any chain or network
(a fake source-of-truth stands in for verify.py). Use it in the pitch/video.

    python scripts/demo_scoring.py

Expected ordering: honest  >>  copycat  >>  fabricator.
"""
from __future__ import annotations

import time

from pop.protocol import Posting
from pop.verify import RawVerification
from pop.reward import build_verdicts, score_miner, compute_weights

NOW = time.time()


def P(company, title, url, h, lag_h=0.0):
    return Posting(company=company, title=title, source_url=url, content_hash=h,
                   discovered_at=NOW - lag_h * 3600, location="Remote")


submissions = {
    1: [P("Acme", "Rust Eng", "https://real/1", "h1"),
        P("Beta", "PM", "https://real/2", "h2"),
        P("Gamma", "Designer", "https://real/3", "h3")],          # honest: 3 real, fresh, first-finder
    2: [P("Acme", "Rust Eng", "https://real/1", "h1", lag_h=48)],  # copycat: dup of h1, found 48h late
    3: [P("Ghost", "Fake", "https://example.invalid", "hX")],      # fabricator: dead link
}

# fake ground truth: content_hash -> (is_live, accuracy)
TRUTH = {"h1": (True, 1.0), "h2": (True, 0.9), "h3": (True, 1.0), "hX": (False, 0.0)}


def fake_verify(p: Posting) -> RawVerification:
    malformed = not (p.company and p.title and p.source_url)
    live, acc = TRUTH.get(p.content_hash, (False, 0.0))
    return RawVerification(is_live=live, is_stale=False, accuracy=acc, malformed=malformed)


verdicts = build_verdicts(submissions, fake_verify, sample_fn=lambda x: x, now=NOW)
scores = {uid: round(score_miner(v), 3) for uid, v in verdicts.items()}
weights = {uid: round(w, 3) for uid, w in compute_weights(scores).items()}

print("miner labels : {1:'honest', 2:'copycat', 3:'fabricator'}")
print("scores       :", scores)
print("weights (emis):", weights)
