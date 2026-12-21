"""Real Maneki board configs + canonical dedup id.

Ported from Maneki's `scripts/non-getro-boards.ts` (a representative, high-signal
subset — the full canonical list lives there and should be kept in sync; ideally
generated from the TS so it never drifts). Getro is Maneki's PRIMARY source
(scripts/scrape.ts via api.getro.com) and is the big coverage expansion — TODO.

`hash_string_id` mirrors Maneki's `lib/id-hash.ts` exactly (sha256, first 7 bytes,
masked to 53 bits) so the subnet's dedup key == Maneki's job id, deterministic
across miners -> clean first-finder detection.
"""
from __future__ import annotations

import hashlib

# ASHBY: api.ashbyhq.com/posting-api/job-board/{org}
ASHBY_BOARDS = [
    {"org": "chainlink-labs", "company": "Chainlink Labs"},
    {"org": "uniswap", "company": "Uniswap"},
    {"org": "eigen-labs", "company": "Eigen Labs"},
    {"org": "ledger", "company": "Ledger"},
    {"org": "matter-labs", "company": "Matter Labs"},
    {"org": "injective", "company": "Injective Labs"},
    {"org": "sahara", "company": "Sahara AI"},
    {"org": "succinct", "company": "Succinct"},
    {"org": "nethermind", "company": "Nethermind"},
    {"org": "binance.us", "company": "Binance.US"},
    {"org": "stellar", "company": "Stellar"},
    {"org": "cointracker", "company": "CoinTracker"},
    {"org": "zircuit", "company": "Zircuit"},
    {"org": "trm-labs", "company": "TRM"},
]

# LEVER: api.{us|eu}.lever.co/v0/postings/{org}?mode=json
LEVER_BOARDS = [
    {"org": "binance", "company": "Binance", "region": "us"},
    {"org": "coingecko", "company": "CoinGecko", "region": "us"},
    {"org": "zerion", "company": "Zerion", "region": "us"},
    {"org": "immutable", "company": "Immutable", "region": "us"},
    {"org": "celestia", "company": "Celestia Labs", "region": "us"},
    {"org": "gate", "company": "Gate", "region": "us"},
    {"org": "swissborg", "company": "SwissBorg", "region": "us"},
    {"org": "certik", "company": "Certik", "region": "us"},
    {"org": "kaiko", "company": "Kaiko", "region": "us"},
    {"org": "centrifuge", "company": "Centrifuge", "region": "us"},
    {"org": "theblockcrypto", "company": "The Block", "region": "us"},
]

# GREENHOUSE: boards-api.greenhouse.io/v1/boards/{org}/jobs?content=true
GREENHOUSE_BOARDS = [
    {"org": "gemini", "company": "Gemini"},
    {"org": "brave", "company": "Brave"},
    {"org": "galaxydigitalservices", "company": "Galaxy"},
    {"org": "securitize", "company": "Securitize"},
    {"org": "blockchain", "company": "Blockchain.com"},
    {"org": "bvnk", "company": "BVNK"},
    {"org": "strike", "company": "Strike"},
    {"org": "luno", "company": "Luno"},
    {"org": "b2c2", "company": "B2C2"},
    {"org": "telcoin", "company": "Telcoin"},
]


def hash_string_id(s: str) -> int:
    """Mirror of Maneki lib/id-hash.ts: sha256, first 7 bytes, masked to 53 bits."""
    buf = hashlib.sha256(s.encode()).digest()
    n = 0
    for i in range(7):
        n = (n << 8) | buf[i]
    n &= (1 << 53) - 1
    return n


def default_source_specs() -> list[str]:
    """All boards as 'ats:org' (lever carries region as 'lever:org:eu')."""
    specs = [f"greenhouse:{b['org']}" for b in GREENHOUSE_BOARDS]
    specs += [f"ashby:{b['org']}" for b in ASHBY_BOARDS]
    for b in LEVER_BOARDS:
        specs.append(f"lever:{b['org']}:{b.get('region', 'us')}")
    return specs
