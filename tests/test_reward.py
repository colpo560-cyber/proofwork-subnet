"""Unit tests for the incentive mechanism (§5). Run: `pytest -q`. No chain/network needed."""
from __future__ import annotations

import time

from pop.protocol import Posting
from pop.verify import RawVerification
from pop.reward import build_verdicts, score_miner, compute_weights

NOW = time.time()


def _p(h, lag_h=0.0):
    return Posting(company="C", title="T", source_url=f"https://x/{h}", content_hash=h,
                   discovered_at=NOW - lag_h * 3600, location="Remote")


def _verify(truth):
    def f(p: Posting) -> RawVerification:
        malformed = not (p.company and p.title and p.source_url)
        live, acc = truth.get(p.content_hash, (False, 0.0))
        return RawVerification(is_live=live, is_stale=False, accuracy=acc, malformed=malformed)
    return f


def test_honest_beats_cheater_and_copycat():
    subs = {
        1: [_p("h1"), _p("h2"), _p("h3")],   # honest
        2: [_p("h1", lag_h=48)],             # copycat (dup, late)
        3: [_p("hX")],                       # fabricator (dead)
    }
    truth = {"h1": (True, 1.0), "h2": (True, 1.0), "h3": (True, 1.0), "hX": (False, 0.0)}
    verdicts = build_verdicts(subs, _verify(truth), sample_fn=lambda x: x, now=NOW)
    scores = {uid: score_miner(v) for uid, v in verdicts.items()}
    assert scores[1] > scores[2] > scores[3]
    assert scores[3] < 0            # fabricator is penalized below zero
    w = compute_weights(scores)
    assert abs(sum(w.values()) - 1.0) < 1e-9
    assert w[1] > w[2] >= 0


def test_first_finder_gets_more_than_duplicate():
    subs = {1: [_p("h1")], 2: [_p("h1", lag_h=1)]}  # same posting, miner 1 first
    truth = {"h1": (True, 1.0)}
    verdicts = build_verdicts(subs, _verify(truth), sample_fn=lambda x: x, now=NOW)
    assert score_miner(verdicts[1]) > score_miner(verdicts[2])
