"""VALIDATOR side: verify a Posting against its LIVE source — objective ground truth.

ATS-aware: for Lever/Greenhouse we hit the STRUCTURED endpoint reconstructed from the
hosted URL (a closed posting 404s there — far more reliable than scraping HTML). For
everything else we GET the hosted URL and check status + content. This is the ungameable
core: you can't fabricate a job that isn't at a real, still-open source.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from urllib.parse import urlparse

from pop.protocol import Posting

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None

_STALE_MARKERS = (
    "no longer accepting", "position filled", "this role is closed",
    "job closed", "posting is closed", "not found", "page not found",
)

_DEAD_STATUS = (404, 410)                 # confirmed gone -> the miner's fault
_TRANSIENT_STATUS = (403, 408, 425, 429)  # bot-block / rate limit / timeout -> NOT the miner's fault


class _Transient(Exception):
    """Source could not be checked right now (rate limit, 5xx, network) — not a dead link."""


@dataclass
class RawVerification:
    is_live: bool        # URL resolves AND page/record matches the claimed posting
    is_stale: bool       # source says closed / filled
    accuracy: float      # [0,1] field match vs source
    malformed: bool      # required fields missing
    unverifiable: bool = False  # couldn't reach the source (rate limit/5xx) — neither reward nor penalty


def detect_ats(url: str) -> str:
    """Route to a structured check where we have one; everything else (other ATSes, a company's
    own careers page, a link from an X/LinkedIn signal) verifies via the generic fetch below."""
    try:
        from pop.ats import detect_ats as _reg
        key = _reg(url)
        return key if key in ("lever", "greenhouse") else "other"
    except Exception:
        h = urlparse(url).netloc.lower()
        if "lever.co" in h:
            return "lever"
        if "greenhouse.io" in h:
            return "greenhouse"
        return "other"


def _field_match(posting: Posting, text: str) -> float:
    text = (text or "").lower()
    checks = [c for c in (posting.company, posting.title, posting.location) if c]
    if not checks:
        return 0.0
    return sum(1 for c in checks if c.lower() in text) / len(checks)


def _status(r):
    """Classify an HTTP response: raise _Transient for rate limit/5xx, else return it."""
    if r.status_code in _TRANSIENT_STATUS or r.status_code >= 500:
        raise _Transient(f"status {r.status_code}")
    return r


def _check_live(ats: str, url: str, client, timeout: float):
    """Return (is_live, text). Dead (404/410) -> (False, ''). Transient -> raises _Transient."""
    if ats == "lever":
        # hosted: https://jobs.lever.co/{company}/{id}  ->  api.lever.co/v0/postings/{company}/{id}
        m = re.search(r"lever\.co/([^/]+)/([^/?#]+)", url)
        if m:
            sub = "api.eu" if "eu.lever.co" in url else "api"
            api = f"https://{sub}.lever.co/v0/postings/{m.group(1)}/{m.group(2)}"
            r = _status(client.get(api, timeout=timeout))
            if r.status_code in _DEAD_STATUS:
                return False, ""
            if r.status_code < 400:
                j = r.json()
                return True, f"{j.get('text','')} {(j.get('categories') or {}).get('location','')}"
    elif ats == "greenhouse":
        # hosted: .../{board}/jobs/{id}  ->  boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}
        m = re.search(r"greenhouse\.io/([^/]+)/jobs/(\d+)", url)
        if m:
            api = f"https://boards-api.greenhouse.io/v1/boards/{m.group(1)}/jobs/{m.group(2)}"
            r = _status(client.get(api, timeout=timeout))
            if r.status_code in _DEAD_STATUS:
                return False, ""
            if r.status_code < 400:
                j = r.json()
                loc = (j.get("location") or {}).get("name", "")
                return True, f"{j.get('title','')} {loc} {j.get('content','')}"
    # fallback: fetch the hosted page
    r = _status(client.get(url, timeout=timeout, follow_redirects=True))
    if r.status_code >= 400:
        return False, ""        # 404/other 4xx (transient ones already raised) -> dead
    return True, r.text


def verify_posting(posting: Posting, timeout: float = 10.0, client=None) -> RawVerification:
    if not (posting.source_url and posting.company and posting.title):
        return RawVerification(False, False, 0.0, malformed=True)
    if httpx is None and client is None:
        raise RuntimeError("httpx not installed; `pip install httpx`")
    owns = client is None
    client = client or httpx.Client(follow_redirects=True)
    ats = detect_ats(posting.source_url)
    try:
        # up to 3 attempts, backing off on transient failures (rate limit / 5xx / network)
        last_transient = None
        for attempt in range(3):
            try:
                live, text = _check_live(ats, posting.source_url, client, timeout)
                break
            except _Transient as e:
                last_transient = e
            except Exception as e:
                last_transient = e           # network/timeout -> treat as transient, retry
            time.sleep(0.6 * (attempt + 1))
        else:
            # never got a definitive answer -> unverifiable: no reward, no penalty
            return RawVerification(False, False, 0.0, malformed=False, unverifiable=True)

        if not live:
            return RawVerification(False, False, 0.0, malformed=False)  # confirmed dead -> penalised
        stale = any(m in text.lower() for m in _STALE_MARKERS)
        acc = _field_match(posting, text)
        return RawVerification(is_live=(acc > 0.0 and not stale), is_stale=stale,
                               accuracy=acc, malformed=False)
    finally:
        if owns:
            client.close()
