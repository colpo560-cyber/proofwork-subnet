"""Discovery method: crawl a company's CAREERS PAGE to find its ATS board URL automatically.

This is how a miner discovers the boards that are NOT name-guessable — above all Workday (needs
host+tenant+site). Start from a domain or careers URL, follow redirects, and scan the HTML for
links/embeds pointing at a known ATS host; parse each into a candidate spec ready for verification.

    domain / careers URL  ->  find ATS links  ->  candidate specs  ->  verify_board / fetch

It's just ONE miner method. Static fetch catches ATS links that live in the HTML (embeds, redirects,
"apply" buttons) — very common. Careers pages that render the board purely client-side (SPA) need a
headless browser; that's a heavier variant a miner may also run.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse
from typing import List, Optional, Set

try:
    import httpx
except Exception:  # pragma: no cover
    httpx = None

from pop.ats import detect_ats

# any absolute URL pointing at a known ATS host
_ATS_URL_RE = re.compile(
    r'https?://[^\s"\'<>)]+?(?:greenhouse\.io|lever\.co|ashbyhq\.com|myworkdayjobs\.com|'
    r'smartrecruiters\.com|recruitee\.com|workable\.com|personio\.|bamboohr\.com|'
    r'teamtailor\.com|breezy\.hr|jobvite\.com|icims\.com)[^\s"\'<>)]*', re.I)

CAREERS_PATHS = ["", "/careers", "/jobs", "/careers/jobs", "/join", "/join-us",
                 "/company/careers", "/about/careers"]


def board_from_url(url: str) -> Optional[str]:
    """Parse a discovered ATS URL into a candidate spec, or None if it isn't a board URL."""
    u = url.split("?")[0]
    host = urlparse(url).netloc.lower()

    m = re.search(r"greenhouse\.io/(?:embed/job_board.*?for=)?([a-zA-Z0-9_-]+)", url, re.I)
    if "greenhouse.io" in host and m:
        return f"greenhouse:{m.group(1)}"
    m = re.search(r"jobs\.lever\.co/([a-zA-Z0-9_-]+)", u, re.I)
    if m:
        return f"lever:{m.group(1)}:us"
    m = re.search(r"jobs\.ashbyhq\.com/([a-zA-Z0-9_-]+)", u, re.I)
    if m:
        return f"ashby:{m.group(1)}"
    m = re.search(r"smartrecruiters\.com/([a-zA-Z0-9_-]+)", u, re.I)
    if m and m.group(1).lower() not in ("v1", "companies"):
        return f"smartrecruiters:{m.group(1)}"
    m = re.search(r"([a-z0-9_-]+)\.recruitee\.com", host, re.I)
    if m:
        return f"recruitee:{m.group(1)}"
    # workday: {tenant}.{dc}.myworkdayjobs.com[/{locale}]/{site}
    m = re.search(r"([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com", host, re.I)
    if m:
        tenant, dc = m.group(1), m.group(2)
        segs = [s for s in urlparse(u).path.split("/") if s]
        segs = [s for s in segs if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", s)]  # drop locale
        if segs:
            return f"workday:{tenant}.{dc}.myworkdayjobs.com:{tenant}:{segs[0]}"
    return None


def find_ats_urls(url: str, client, timeout: float = 12.0) -> Set[str]:
    """Fetch a page (following redirects) and return any ATS URLs it points to."""
    found: Set[str] = set()
    try:
        r = client.get(url, timeout=timeout, follow_redirects=True)
        if detect_ats(str(r.url)) != "careers":   # the page itself redirected onto an ATS
            found.add(str(r.url))
        found.update(_ATS_URL_RE.findall(r.text or ""))
    except Exception:
        pass
    return found


def crawl_company(seed: str, client=None, try_paths: bool = True) -> List[str]:
    """From a domain or careers URL, discover the company's ATS board spec(s)."""
    if httpx is None and client is None:
        raise RuntimeError("httpx not installed")
    owns = client is None
    client = client or httpx.Client(follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
    base = seed if seed.startswith("http") else f"https://{seed}"
    root = f"{urlparse(base).scheme}://{urlparse(base).netloc}"
    targets = [base]
    if try_paths and base.rstrip("/") == root:
        targets += [root + p for p in CAREERS_PATHS if p]
    specs: Set[str] = set()
    try:
        for t in targets:
            for u in find_ats_urls(t, client):
                s = board_from_url(u)
                if s:
                    specs.add(s)
            if specs:
                break   # found the board, stop crawling more paths
    finally:
        if owns:
            client.close()
    return sorted(specs)
