"""Candidate GENERATION — the missing half of discovery.

Filtering a hand-list of boards doesn't scale: you'd have to already know each company's ATS and
exact slug. The thing that DOES scale is company NAMES — they're abundant and harvestable from any
directory, funding feed, YC/Crunchbase list, or VC talent network (Getro). This module turns a
stream of names into ATS probe candidates; the discovery gates (pop.discover) then verify which are
real, active, novel boards.

    names (abundant, autonomous)  ->  slug guesses  ->  (ats, org) candidates  ->  verify_board

In production the names come from a live feed (see `names_from_getro` TODO), so no human maintains
a list. Here `names_from_seed` returns a static list only to demonstrate the generator.
"""
from __future__ import annotations

import re
from typing import List, Tuple

# ATS platforms to try for each name (the world's major ATSes with a public enumeration API).
_ATSES: List[Tuple[str, str]] = [("greenhouse", ""), ("ashby", ""), ("lever", "us"),
                                 ("smartrecruiters", ""), ("recruitee", "")]
_SUFFIXES = ("-labs", "-inc", "-io", "-ai", "-xyz", "-com", "-technologies",
             "-foundation", "-network", "-protocol", "-finance")


def slugify(name: str) -> List[str]:
    """A company name -> a few plausible ATS org slugs (how boards are actually named)."""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not base:
        return []
    variants = {base, base.replace("-", "")}
    for suf in _SUFFIXES:
        if base.endswith(suf) and len(base) > len(suf) + 1:
            variants.add(base[: -len(suf)])
    return [v for v in variants if len(v) >= 2]


def candidates_from_names(names: List[str]) -> List[Tuple[str, str, str]]:
    """Expand company names into deduped (ats, org, region) probe candidates across all ATSes."""
    out, seen = [], set()
    for name in names:
        for org in slugify(name):
            for ats, region in _ATSES:
                key = (ats, org)
                if key in seen:
                    continue
                seen.add(key)
                out.append((ats, org, region or "us"))
    return out


def names_from_seed() -> List[str]:
    """DEMO name source — a harvested-looking list of companies (names are public & abundant).
    In production this is replaced by a live feed; the rest of the pipeline is unchanged."""
    return [
        "Phantom", "Alchemy", "Flashbots", "Gnosis", "Worldcoin", "Polymarket",
        "Lido", "Aave", "Safe Global", "OpenSea", "Blockdaemon", "Figment",
        "Chainalysis", "Dune", "Farcaster", "Aztec", "Rainbow", "Nansen",
        "Uniswap", "Gemini",            # already-covered -> should be rejected as not novel
        "Totally Made Up Co", "Zzzqqq Nonexistent",   # junk -> rejected (no board)
    ]


# TODO(getro): names_from_getro(network_id) -> POST api.getro.com/.../search/jobs, read the
# company list from each VC talent network (hundreds per network) — the real autonomous firehose.
