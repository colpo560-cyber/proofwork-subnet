"""PoP incentive mechanism (PROPOSAL §5) — the 30%-weighted core.

    S_miner = Σ_i [ R_base · A_i · F_i · U_i ]  −  Σ_j P_j
    weights = normalize( max(0, S_miner) )     -> subtensor.set_weights

Pure Python, no bittensor/chain dependency, so it is unit-testable and demoable
immediately (see scripts/demo_scoring.py).

Robustness (see PROPOSAL §5):
  - ground truth = live source (verify.py) -> fabrication impossible
  - U (first-finder) kills copy/free-riding
  - penalties punish dead links / stale / malformed / self-duplicates
  - random secret sampling happens in the validator (neurons/validator.py)
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Dict, List

from pop.protocol import Posting
from pop.verify import RawVerification

# --- tunable params ---
R_BASE = 1.0
FRESHNESS_HALFLIFE_H = 24.0     # discovery recency halves every 24h
U_FIRST = 1.0                   # uniqueness weight for the first finder
U_DUP = 0.2                     # ...for later duplicates of the same posting
PENALTY_DEAD = 2.0              # fabricated / unreachable link
PENALTY_STALE = 1.5            # closed job submitted as open
PENALTY_MALFORMED = 1.0
PENALTY_SELF_DUP = 1.0


@dataclass
class Verdict:
    is_real: bool
    A: float       # accuracy  [0,1]
    F: float       # freshness (0,1]
    U: float       # uniqueness / first-finder
    penalty: float


def _freshness(discovered_at: float, now: float) -> float:
    lag_h = max(0.0, now - discovered_at) / 3600.0
    return 0.5 ** (lag_h / FRESHNESS_HALFLIFE_H)


def build_verdicts(
    submissions: Dict[int, List[Posting]],
    verify_fn: Callable[[Posting], RawVerification],
    sample_fn: Callable[[List[Posting]], List[Posting]],
    now: float | None = None,
) -> Dict[int, List[Verdict]]:
    """Turn raw miner submissions into scored verdicts.

    `sample_fn` is the validator's SECRET random sampler (identity in the demo).
    First-finder is decided by earliest `discovered_at` across all miners.
    """
    now = now or time.time()

    # global first-finder registry: content_hash -> uid with the earliest discovery
    first_seen: Dict[str, int] = {}
    flat = [(p.discovered_at, uid, p) for uid, posts in submissions.items() for p in posts]
    for _, uid, p in sorted(flat, key=lambda x: x[0]):
        first_seen.setdefault(p.content_hash, uid)

    verdicts: Dict[int, List[Verdict]] = {uid: [] for uid in submissions}
    for uid, posts in submissions.items():
        seen_self: set[str] = set()
        for p in sample_fn(posts):
            rv = verify_fn(p)
            if getattr(rv, "unverifiable", False):
                continue  # source couldn't be checked (rate limit/5xx) — neither reward nor penalty
            penalty = 0.0
            if rv.malformed:
                penalty += PENALTY_MALFORMED
            elif not rv.is_live:
                penalty += PENALTY_DEAD
            if rv.is_stale:
                penalty += PENALTY_STALE
            if p.content_hash in seen_self:
                penalty += PENALTY_SELF_DUP
            seen_self.add(p.content_hash)

            is_real = rv.is_live and not rv.is_stale and not rv.malformed
            U = U_FIRST if first_seen.get(p.content_hash) == uid else U_DUP
            verdicts[uid].append(Verdict(
                is_real=is_real, A=rv.accuracy, F=_freshness(p.discovered_at, now),
                U=U, penalty=penalty,
            ))
    return verdicts


def score_miner(verdicts: List[Verdict]) -> float:
    s = 0.0
    for v in verdicts:
        if v.is_real:
            s += R_BASE * v.A * v.F * v.U
        s -= v.penalty
    return s


def compute_weights(scores: Dict[int, float]) -> Dict[int, float]:
    """Normalize non-negative scores into a weight vector summing to 1."""
    clipped = {uid: max(0.0, s) for uid, s in scores.items()}
    total = sum(clipped.values())
    if total <= 0:
        n = len(scores)
        return {uid: 1.0 / n for uid in scores} if n else {}
    return {uid: v / total for uid, v in clipped.items()}
