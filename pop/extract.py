"""MINER side: produce Postings from real ATS public APIs — aligned to Maneki.

Endpoints, dedup id (hash_string_id) and board list match Maneki's
`lib/sources/*` + `scripts/non-getro-boards.ts`. A miner scrapes the SAME public
sources the validator later verifies against, so every submission is checkable.

Source specs: "greenhouse:org" | "ashby:org" | "lever:org:region".
With no sources -> uses the real Maneki board subset (pop.sources).

TODO(getro): Maneki's PRIMARY source is Getro (SSR __NEXT_DATA__ + POST
api.getro.com/api/v2/collections/{networkId}/search/jobs). That's the big
coverage expansion — port scripts/scrape.ts's Getro path next.
"""
from __future__ import annotations

import re
import time
from datetime import datetime
from typing import List, Optional

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None

from pop.protocol import Posting
from pop.sources import hash_string_id, default_source_specs

_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
       "Accept": "application/json"}


def _iso_to_ts(s: Optional[str]) -> Optional[float]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _remote(location: Optional[str], workplace: Optional[str] = None) -> bool:
    wp = (workplace or "").lower()
    return wp == "remote" or "remote" in (location or "").lower()


def _mk(source, org, ext_id, company, title, url, location=None,
        remote=None, posted_at=None) -> Posting:
    return Posting(
        company=company, title=title, source_url=url,
        content_hash=str(hash_string_id(f"{source}:{org}:{ext_id}")),
        discovered_at=time.time(), source=source, posted_at=posted_at,
        location=location, remote=remote,
    )


def from_greenhouse(org: str, client) -> List[Posting]:
    r = client.get(f"https://boards-api.greenhouse.io/v1/boards/{org}/jobs?content=true",
                   headers=_UA, timeout=15)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        loc = (j.get("location") or {}).get("name")
        out.append(_mk("greenhouse", org, j.get("id"), org, j.get("title", ""),
                       j.get("absolute_url", ""), location=loc, remote=_remote(loc),
                       posted_at=_iso_to_ts(j.get("first_published") or j.get("updated_at"))))
    return out


def from_lever(org: str, client, region: str = "us") -> List[Posting]:
    sub = "api.eu" if region == "eu" else "api"
    r = client.get(f"https://{sub}.lever.co/v0/postings/{org}?mode=json",
                   headers=_UA, timeout=15)
    r.raise_for_status()
    out = []
    for j in r.json():
        cats = j.get("categories") or {}
        loc = cats.get("location")
        created = j.get("createdAt")
        out.append(_mk("lever", org, j.get("id"), org, j.get("text", ""),
                       j.get("hostedUrl", ""), location=loc,
                       remote=_remote(loc, j.get("workplaceType")),
                       posted_at=(created / 1000.0 if isinstance(created, (int, float)) else None)))
    return out


def from_ashby(org: str, client) -> List[Posting]:
    r = client.get(f"https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true",
                   headers=_UA, timeout=15)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        loc = j.get("location")
        out.append(_mk("ashby", org, j.get("id"), org, j.get("title", ""),
                       j.get("jobUrl", ""), location=loc,
                       remote=(bool(j.get("isRemote")) or _remote(loc, j.get("workplaceType"))),
                       posted_at=_iso_to_ts(j.get("publishedAt"))))
    return out


def from_smartrecruiters(org: str, client) -> List[Posting]:
    # public: https://api.smartrecruiters.com/v1/companies/{company}/postings
    r = client.get(f"https://api.smartrecruiters.com/v1/companies/{org}/postings?limit=100",
                   headers=_UA, timeout=15)
    r.raise_for_status()
    out = []
    for j in r.json().get("content", []):
        loc = ((j.get("location") or {}).get("city") or "")
        url = (j.get("ref") or j.get("applyUrl")
               or f"https://jobs.smartrecruiters.com/{org}/{j.get('id')}")
        out.append(_mk("smartrecruiters", org, j.get("id"), org, j.get("name", ""),
                       url, location=loc, remote=_remote(loc),
                       posted_at=_iso_to_ts(j.get("releasedDate"))))
    return out


def from_recruitee(org: str, client) -> List[Posting]:
    # public: https://{company}.recruitee.com/api/offers/
    r = client.get(f"https://{org}.recruitee.com/api/offers/", headers=_UA, timeout=15)
    r.raise_for_status()
    out = []
    for j in r.json().get("offers", []):
        loc = j.get("location") or j.get("city")
        out.append(_mk("recruitee", org, j.get("id"), org, j.get("title", ""),
                       j.get("careers_url") or j.get("careers_apply_url", ""), location=loc,
                       remote=_remote(loc, j.get("remote") and "remote"),
                       posted_at=_iso_to_ts(j.get("published_at"))))
    return out


def _parse_workday_posted(raw: Optional[str]) -> Optional[float]:
    """Workday feeds give a RELATIVE date ('Posted 5 Days Ago', 'Posted Today') -> approx ts."""
    if not raw:
        return None
    s = raw.lower()
    now = time.time()
    if "today" in s:
        return now
    if "yesterday" in s:
        return now - 86400
    for pat, mult in ((r"(\d+)\+?\s*day", 86400), (r"(\d+)\+?\s*week", 7 * 86400),
                      (r"(\d+)\+?\s*month", 30 * 86400)):
        m = re.search(pat, s)
        if m:
            return now - int(m.group(1)) * mult
    return None


def from_workday(host: str, tenant: str, site: str, client) -> List[Posting]:
    """Workday (myworkdayjobs) — the world's biggest enterprise ATS. Needs host+tenant+site
    (not name-guessable), so a miner discovers the myworkdayjobs URL then enumerates it here.
    POST https://{host}/wday/cxs/{tenant}/{site}/jobs, paginated by offset (max 20/page)."""
    endpoint = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    out: List[Posting] = []
    offset, total, LIMIT = 0, None, 20
    while True:
        r = client.post(endpoint, headers=_UA,
                        json={"appliedFacets": {}, "limit": LIMIT, "offset": offset, "searchText": ""},
                        timeout=15)
        r.raise_for_status()
        data = r.json()
        batch = data.get("jobPostings", []) or []
        if total is None:
            total = data.get("total", len(batch))
        for p in batch:
            jid = (p.get("bulletFields") or [p.get("externalPath")])[0]
            loc = p.get("locationsText")
            if loc and re.search(r"\d+\s+locations", loc, re.I):
                loc = None
            out.append(_mk("workday", f"{tenant}:{site}", jid, site, p.get("title", ""),
                           f"https://{host}/{site}{p.get('externalPath', '')}",
                           location=loc, remote=bool(loc and "remote" in loc.lower()),
                           posted_at=_parse_workday_posted(p.get("postedOn"))))
        offset += LIMIT
        if not batch or offset >= (total or 0) or offset > 2000:
            break
    return out


def _dispatch(spec: str, client) -> List[Posting]:
    parts = spec.split(":")
    ats, org = parts[0], parts[1]
    if ats == "workday" and len(parts) >= 4:   # workday:HOST:TENANT:SITE
        return from_workday(parts[1], parts[2], parts[3], client)
    if ats == "greenhouse":
        return from_greenhouse(org, client)
    if ats == "ashby":
        return from_ashby(org, client)
    if ats == "lever":
        return from_lever(org, client, region=(parts[2] if len(parts) > 2 else "us"))
    if ats == "smartrecruiters":
        return from_smartrecruiters(org, client)
    if ats == "recruitee":
        return from_recruitee(org, client)
    return []


def fetch_postings(sources: List[str], window_hours: int) -> List[Posting]:
    """Pull + normalize + dedup postings from the given sources (real Maneki boards by default)."""
    if httpx is None:
        raise RuntimeError("httpx not installed; `pip install httpx`")
    specs = sources or default_source_specs()
    out: List[Posting] = []
    with httpx.Client(follow_redirects=True) as c:
        for spec in specs:
            try:
                out += _dispatch(spec, c)          # tolerate per-source failures
            except Exception:
                continue
    seen, dedup = set(), []
    for p in out:
        if p.content_hash in seen:
            continue
        seen.add(p.content_hash)
        dedup.append(p)
    from pop.categorize import categorize_all   # tag each posting with a vertical
    return categorize_all(dedup)


def fetch_postings_cheater(sources: List[str], window_hours: int) -> List[Posting]:
    """Demo adversary: fabricates a dead URL. Proves the mechanism punishes it."""
    return [Posting(company="Ghost Inc", title="Fake Job",
                    source_url="https://example.invalid/nope",
                    content_hash="deadbeefdeadbeef", discovered_at=time.time())]
