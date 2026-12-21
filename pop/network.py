"""The decentralized coverage network — the miner's real job is to SUBMIT and have it VERIFIED.

No one owns the source list. Any miner (anyone can run one) submits companies/boards it discovered
by ANY method (Getro, Crunchbase, X, crawling, enumeration, private deals). Submission is verified
at admission — resolves + its jobs verify at source + actively hiring + NOVEL to the network — and
only real, new boards are admitted, credited to the first miner that found them (first-finder).

Network coverage = the UNION of what every miner has submitted. It grows because more miners with
more methods submit more companies — not because anyone configures a feed. A miner that submits
junk/fake/already-covered earns nothing: verification-at-admission is the audit, so lying doesn't pay.
"""
from __future__ import annotations

import contextlib
import json
import os
import time
from typing import List, Tuple

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None
try:
    import fcntl   # unix only; present in the linux containers where daemons run
except Exception:  # pragma: no cover
    fcntl = None

from pop.discover import verify_board

COVERAGE_PATH = os.getenv("POP_COVERAGE", os.path.join(os.path.dirname(__file__), "..", "data", "coverage.json"))


@contextlib.contextmanager
def _lock():
    """Cross-process lock so concurrent miners don't clobber the shared coverage file."""
    os.makedirs(os.path.dirname(COVERAGE_PATH), exist_ok=True)
    f = open(COVERAGE_PATH + ".lock", "w")
    try:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)
        yield
    finally:
        if fcntl:
            try:
                fcntl.flock(f, fcntl.LOCK_UN)
            except Exception:
                pass
        f.close()


def load_coverage() -> dict:
    try:
        with open(COVERAGE_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def save_coverage(cov: dict) -> None:
    os.makedirs(os.path.dirname(COVERAGE_PATH), exist_ok=True)
    with open(COVERAGE_PATH, "w") as f:
        json.dump(cov, f, indent=1)


def _known(cov: dict) -> set:
    out = set()
    for spec in cov:
        p = spec.split(":")
        out.add((p[0], p[1]))
    return out


def submit(miner: str, candidates: List[Tuple[str, str, str]], client=None, now: float | None = None):
    """A miner submits discovered candidates. Each is VERIFIED against the live source and the
    current network coverage; good + novel boards are admitted and credited to this miner.
    Returns (admitted, rejected) verdict lists."""
    if httpx is None and client is None:
        raise RuntimeError("httpx not installed")
    now = now or time.time()
    owns = client is None
    client = client or httpx.Client(follow_redirects=True)
    admitted, rejected = [], []
    try:
        with _lock():                      # authoritative novelty + write under lock
            cov = load_coverage()
            known = _known(cov)
            for ats, org, region in candidates:
                v = verify_board(ats, org, client, known, region=region)
                if v.good:
                    cov[f"{ats}:{org}"] = {
                        "found_by": miner, "first_seen": now, "ats": ats, "org": org,
                        "region": region, "job_count": v.job_count, "newest_age_days": v.newest_age_days,
                    }
                    known.add((ats, org))
                    admitted.append(v)
                else:
                    rejected.append(v)
            save_coverage(cov)
    finally:
        if owns:
            client.close()
    return admitted, rejected


def coverage_summary() -> dict:
    cov = load_coverage()
    by_miner, jobs = {}, 0
    for spec, meta in cov.items():
        by_miner[meta["found_by"]] = by_miner.get(meta["found_by"], 0) + 1
        jobs += meta.get("job_count", 0)
    return {"boards": len(cov), "jobs_reachable": jobs,
            "discovered_by": dict(sorted(by_miner.items(), key=lambda kv: kv[1], reverse=True))}
