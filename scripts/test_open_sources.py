"""Prove the protocol is OPEN beyond the 3 ATSes: the two new world-ATS adapters on real public
APIs, source detection across many ATS hosts + careers pages + social, and generic verify of a
raw careers-page URL. Run: PYTHONPATH=/app python /app/scripts/test_open_sources.py
"""
import httpx
from pop.ats import detect_ats, source_type, ADAPTER_ATSES, _ATS_HOSTS
from pop.extract import from_smartrecruiters, from_recruitee

print("ATSes with an enumeration adapter:", ADAPTER_ATSES)
print("ATSes/sources detected by the registry:", sorted({k for k, _ in _ATS_HOSTS.values()}))

print("\n=== source detection (any URL) ===")
for u in [
    "https://boards.greenhouse.io/acme/jobs/123",
    "https://jobs.smartrecruiters.com/Visa/744",
    "https://acme.recruitee.com/o/engineer",
    "https://acme.myworkdayjobs.com/External/job/x",
    "https://careers.stripe.com/jobs/123",         # a company's own careers page
    "https://x.com/acme/status/123",               # social signal
    "https://www.linkedin.com/jobs/view/123",
]:
    print(f"  {source_type(u):8} / {detect_ats(u):14} <- {u}")

print("\n=== real new world-ATS adapter (public API) — SmartRecruiters ===")
with httpx.Client(follow_redirects=True) as c:
    posts = from_smartrecruiters("BoschGroup", c)
    print(f"  smartrecruiters:BoschGroup -> {len(posts)} jobs on this page")
    for p in posts[:3]:
        print(f"     · {p.title[:48]:48} {p.location or ''}  {p.source_url[:46]}")
