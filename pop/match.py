"""v0 matcher (stage S6, pre-miner): transparent skills-overlap + verified-artifact bonus.

This is the single-model placeholder. Phase 2 replaces `rank()` with a competitive
market of miners whose rankings are scored by real hire outcomes (S12). The Gateway
and flow_demo both call this so there is one matcher definition.
"""
from __future__ import annotations

from typing import Any


def required_skills(title: str) -> set[str]:
    """Crude role -> required-skills heuristic. Prod: from full JD (stage S2)."""
    t = (title or "").lower()
    req: set[str] = set()
    if any(k in t for k in ("smart contract", "solidity", "protocol")):
        req |= {"solidity", "evm", "audit", "security"}
    if "rust" in t:
        req |= {"rust"}
    if any(k in t for k in ("security", "audit")):
        req |= {"audit", "security"}
    if any(k in t for k in ("frontend", "react", "ui")):
        req |= {"react", "typescript", "frontend"}
    if any(k in t for k in ("backend", "infrastructure", "platform")):
        req |= {"backend"}
    if any(k in t for k in ("data", "ml", "ai", "machine learning")):
        req |= {"python", "ml", "data"}
    if not req:
        req = {"engineering"}
    return req


def match_score(candidate: dict[str, Any], req: set[str]) -> int:
    skills = set(candidate.get("skills", []))
    audits = candidate.get("verified_audits", 0)
    if not req:
        return 0
    overlap = len(skills & req) / len(req)            # skills fit
    audit_bonus = min(audits, 3) / 3.0                 # verified work (S4)
    return round(100 * (0.7 * overlap + 0.3 * audit_bonus))


def rank(candidates: list[dict[str, Any]], title: str):
    """Return (required_skills, ranked_candidates_desc)."""
    req = required_skills(title)
    scored = [{
        "name": c.get("name"),
        "match": match_score(c, req),
        "matched_skills": sorted(set(c.get("skills", [])) & req),
        "verified_audits": c.get("verified_audits", 0),
    } for c in candidates]
    scored.sort(key=lambda x: x["match"], reverse=True)
    return req, scored
