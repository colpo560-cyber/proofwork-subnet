"""Discover ATS boards by CRAWLING careers pages — incl. non-name-guessable ones (Workday).
Run: PYTHONPATH=/app python /app/scripts/crawl_demo.py
"""
import httpx
from pop.crawl import crawl_company

SEEDS = [
    "https://www.coinbase.com/careers/positions",
    "https://chainlinklabs.com/careers",
    "https://uniswap.org/careers",
    "https://www.gemini.com/careers",
    "https://www.coindesk.com/careers",
    "https://www.bullish.com/careers",
    "https://www.circle.com/careers",
    "https://www.kraken.com/careers",
]

print("crawling careers pages -> discovered ATS board specs\n")
with httpx.Client(follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
    for seed in SEEDS:
        try:
            specs = crawl_company(seed, c)
            if specs:
                print(f"  {seed}")
                for s in specs:
                    print(f"       -> {s}")
            else:
                print(f"  {seed}  (no ATS link found in HTML — likely a JS-rendered board)")
        except Exception as e:
            print(f"  {seed}  ERROR {type(e).__name__}")
