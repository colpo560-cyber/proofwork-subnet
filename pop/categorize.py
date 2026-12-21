"""Tag each posting with a vertical/function category — so one verified feed powers many
use-cases (a Web3 board, an AI board, a Security board, an API filterable by vertical).

Deterministic, transparent v0 (title + skills keywords). Priority order matters: specialised
verticals (web3, ai-ml) win over the generic "engineering" catch-all. In the subnet this is a
natural miner/validator signal too — a mis-categorised posting is a quality miss.
"""
from __future__ import annotations

from typing import Optional

from pop.protocol import Posting

# (category, keywords) in PRIORITY order — first match wins.
CATEGORY_RULES = [
    ("web3", ["smart contract", "solidity", "blockchain", "defi", "web3", "crypto",
              "protocol engineer", "evm", "onchain", "on-chain", "consensus", "rollup",
              "zero knowledge", "zk ", "tokenomics", "validator", "wallet", "staking"]),
    ("ai-ml", ["machine learning", " ml ", "ml engineer", "ai engineer", " ai ",
               "artificial intelligence", "llm", "genai", "generative ai", "nlp",
               "computer vision", "deep learning", "data scientist", "research scientist",
               "applied scientist", "ml ops", "mlops"]),
    ("security", ["security", "audit", "pentest", "penetration", "appsec", "infosec",
                  "vulnerability", "red team", "soc analyst", "cryptography"]),
    ("data", ["data engineer", "data analyst", "analytics", "data platform",
              "data warehouse", " etl ", "business intelligence", " bi "]),
    ("design", ["designer", " ux", "ui/", "product design", "brand design", "graphic"]),
    ("product", ["product manager", "product owner", "program manager", "technical product"]),
    ("marketing", ["marketing", "growth", "content", "social media", "community",
                   "brand", " seo", "communications", "public relations"]),
    ("sales-bd", ["sales", "business development", "account executive", "partnerships",
                  "revenue", "account manager"]),
    ("operations", ["compliance", "legal", "counsel", "finance", "accounting", "people ops",
                    "human resources", "recruit", "talent", "operations", "risk", "hr ",
                    "office manager", "payroll", "treasury"]),
    ("engineering", ["engineer", "developer", "software", "backend", "frontend",
                     "full stack", "fullstack", "sre", "devops", "platform",
                     "infrastructure", "qa ", "test engineer", "technical"]),
]

CATEGORIES = [c for c, _ in CATEGORY_RULES] + ["other"]


def categorize_text(title: str, skills: Optional[list] = None) -> str:
    t = f" {(title or '').lower()} "
    if skills:
        t += " " + " ".join(s.lower() for s in skills) + " "
    for cat, kws in CATEGORY_RULES:
        if any(kw in t for kw in kws):
            return cat
    return "other"


def categorize(p: Posting) -> str:
    return categorize_text(p.title, getattr(p, "skills", None))


def categorize_all(postings):
    """Set .category on each posting in place and return them."""
    for p in postings:
        try:
            p.category = categorize(p)
        except Exception:
            pass
    return postings


def category_counts(postings) -> dict:
    counts = {}
    for p in postings:
        c = getattr(p, "category", None) or categorize(p)
        counts[c] = counts.get(c, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True))
