"""Source-agnostic registry — the protocol is OPEN to any source, not locked to 3 ATSes.

The only invariant is verify-at-source on the resulting job URL. Sources are just discovery
CHANNELS that resolve to a verifiable posting:

  TYPE "ats"     — the world's structured ATSes (API/predictable URLs). Enumerable + API-verifiable.
  TYPE "careers" — a company's own careers page (custom HTML). Verified by generic fetch + content match.
  TYPE "social"  — X / LinkedIn "we're hiring" signals. These are LEADS (heavy anti-bot), not sources:
                   a miner resolves the signal to a real apply URL (ATS or careers), and THAT is verified.

`has_adapter=True` means we can ENUMERATE a board (list its jobs) via a public API. Everything else is
still usable: a miner submits individual posting URLs and verify-at-source checks them generically.
"""
from __future__ import annotations

from urllib.parse import urlparse

# host-substring -> (ats key, has board-enumeration adapter)
_ATS_HOSTS = {
    "greenhouse.io": ("greenhouse", True),
    "boards.greenhouse.io": ("greenhouse", True),
    "lever.co": ("lever", True),
    "ashbyhq.com": ("ashby", True),
    "smartrecruiters.com": ("smartrecruiters", True),
    "recruitee.com": ("recruitee", True),
    # major ATSes — detected; verified generically until an enumeration adapter is added
    "myworkdayjobs.com": ("workday", False),
    "workable.com": ("workable", False),
    "personio.": ("personio", False),
    "bamboohr.com": ("bamboohr", False),
    "icims.com": ("icims", False),
    "jobvite.com": ("jobvite", False),
    "teamtailor.com": ("teamtailor", False),
    "breezy.hr": ("breezy", False),
    "applytojob.com": ("jazzhr", False),
    "rippling.com": ("rippling", False),
    "getro.com": ("getro", False),
    "paylocity.com": ("paylocity", False),
    "successfactors.com": ("successfactors", False),
    "taleo.net": ("taleo", False),
}

# ATSes we can enumerate a board for (have an adapter in pop.extract)
ADAPTER_ATSES = sorted({key for (key, has) in _ATS_HOSTS.values() if has})


def detect_ats(url: str) -> str:
    """Return the ATS key for a URL, or 'careers' for a company's own site (generic verify)."""
    host = urlparse(url or "").netloc.lower()
    for frag, (key, _) in _ATS_HOSTS.items():
        if frag in host:
            return key
    return "careers"   # not a known ATS host -> treat as a careers page, verify generically


def source_type(url: str) -> str:
    host = urlparse(url or "").netloc.lower()
    if "x.com" in host or "twitter.com" in host or "linkedin.com" in host:
        return "social"
    return "ats" if detect_ats(url) != "careers" else "careers"
