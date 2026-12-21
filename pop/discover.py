"""Autonomous SOURCE discovery + its verification layer.

The job list must not be hand-maintained — it must grow itself. Discovery is a miner task:
a miner proposes candidate boards (from funding feeds, slug enumeration, crawls, VC networks),
and the validator decides whether each is a GOOD, NEW source using an objective check — the
same verify-at-source primitive, lifted to the board level:

    a discovered board is "good"  iff
        it RESOLVES (the ATS API returns a real board)
        AND it has LIVE JOBS that VERIFY at their source (sampled)
        AND it is NOVEL (not already covered)

This is ungameable: a miner can't submit a junk/fake slug for reward, because the validator
probes the same slug and the postings must verify. Reward for a good novel board = first-finder,
so miners are paid to keep hunting for new companies — forever. That is how the system finds
the companies of five years from now without anyone maintaining a list.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None

from pop.extract import (from_greenhouse, from_lever, from_ashby,
                         from_smartrecruiters, from_recruitee)
from pop.verify import verify_posting
from pop.sources import default_source_specs

_TRANSIENT_STATUS = {403, 408, 425, 429}   # bot-block / rate limit (plus any >= 500)


def known_boards() -> set[Tuple[str, str]]:
    """The (ats, org) pairs already covered — the novelty baseline."""
    out = set()
    for spec in default_source_specs():
        parts = spec.split(":")
        out.add((parts[0], parts[1]))
    return out


def probe(ats: str, org: str, client, region: str = "us") -> Tuple[List, bool]:
    """Hit the ATS API for this org, retrying transient failures.
    Returns (postings, unverifiable). A confirmed-absent board (404) -> ([], False);
    a transient failure (rate limit / 5xx / network) after retries -> ([], True) so the
    validator marks it 'couldn't check' instead of wrongly declaring 'no board'."""
    fn = {
        "greenhouse": lambda: from_greenhouse(org, client),
        "ashby": lambda: from_ashby(org, client),
        "lever": lambda: from_lever(org, client, region=region),
        "smartrecruiters": lambda: from_smartrecruiters(org, client),
        "recruitee": lambda: from_recruitee(org, client),
    }.get(ats)
    if fn is None:
        return [], False
    for attempt in range(3):
        try:
            return fn(), False
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if not (code in _TRANSIENT_STATUS or code >= 500):
                return [], False          # 404/other 4xx -> genuinely no board
        except Exception:
            pass                           # timeout / connection -> transient, retry
        time.sleep(0.6 * (attempt + 1))
    return [], True                        # never got a definitive answer


@dataclass
class BoardVerdict:
    ats: str
    org: str
    resolves: bool
    job_count: int
    verify_rate: float      # fraction of a sample that is live-at-source
    novel: bool
    good: bool
    reason: str
    recent: bool = False         # has at least one posting within max_age_days
    newest_age_days: Optional[int] = None
    unverifiable: bool = False   # couldn't reach the ATS (rate limit/transient) — unknown, not junk
    sample_postings: list = field(default_factory=list)


def _recency(posts, max_age_days: int):
    """(has_recent, newest_age_in_days). Requirement: the board must be ACTIVELY hiring —
    at least one listing posted within the last max_age_days (default 3 months)."""
    now = time.time()
    dated = [p.posted_at for p in posts if getattr(p, "posted_at", None)]
    if not dated:
        return False, None
    newest = max(dated)
    age_days = int((now - newest) / 86400)
    return (now - newest) <= max_age_days * 86400, age_days


def verify_board(ats: str, org: str, client, known: set, *, region: str = "us",
                 sample: int = 3, min_jobs: int = 1, min_verify: float = 0.5,
                 max_age_days: int = 90) -> BoardVerdict:
    """The discovery verification LAYER — objective quality check for one candidate board.
    A board qualifies only if it RESOLVES + its jobs VERIFY at source + it is ACTIVELY hiring
    (a listing within max_age_days, default 3 months) + it is NOVEL."""
    novel = (ats, org) not in known
    posts, unverifiable = probe(ats, org, client, region)
    resolves = len(posts) > 0
    checked = posts[:sample]
    live = sum(1 for p in checked if verify_posting(p, client=client).is_live) if checked else 0
    verify_rate = (live / len(checked)) if checked else 0.0
    recent, newest_age = _recency(posts, max_age_days)

    if unverifiable and not resolves:
        reason = "couldn't check right now (rate limit / transient) — retry later"
    elif not resolves:
        reason = "no live board (ATS returned nothing)"
    elif len(posts) < min_jobs:
        reason = f"too few jobs ({len(posts)})"
    elif verify_rate < min_verify:
        reason = f"postings don't verify at source ({verify_rate:.0%})"
    elif not recent:
        reason = (f"not actively hiring (newest posting {newest_age}d old > {max_age_days}d)"
                  if newest_age is not None else "no dated postings to confirm recent activity")
    elif not novel:
        reason = "already covered (not novel)"
    else:
        reason = f"GOOD: {len(posts)} jobs, {verify_rate:.0%} verified, active ({newest_age}d), new company"
    good = (resolves and len(posts) >= min_jobs and verify_rate >= min_verify
            and recent and novel)
    return BoardVerdict(ats, org, resolves, len(posts), round(verify_rate, 2), novel, good, reason,
                        recent=recent, newest_age_days=newest_age,
                        unverifiable=unverifiable, sample_postings=checked)


def discover(candidates: List[Tuple[str, str, str]], known: Optional[set] = None,
             client=None) -> List[BoardVerdict]:
    """Run the verification layer over candidate (ats, org, region) boards.
    `candidates` come from a miner's discovery signal (funding feeds, enumeration, crawls)."""
    if httpx is None and client is None:
        raise RuntimeError("httpx not installed")
    known = known_boards() if known is None else known
    owns = client is None
    client = client or httpx.Client(follow_redirects=True)
    try:
        return [verify_board(ats, org, client, known, region=region)
                for (ats, org, region) in candidates]
    finally:
        if owns:
            client.close()
