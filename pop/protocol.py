"""PoP subnet protocol — the synapse miners and validators exchange.

Drop into a cloned `latent-to/bittensor-subnet-template` (rename its `template`
package usage to `pop`). Falls back to a plain pydantic base when bittensor is
not installed, so reward.py / verify.py stay unit-testable with no chain.
"""
from __future__ import annotations

from typing import List, Optional
import pydantic

try:
    import bittensor as bt
    _SynapseBase = bt.Synapse
except Exception:  # bittensor not installed -> still allow importing models for tests
    _SynapseBase = pydantic.BaseModel


class Posting(pydantic.BaseModel):
    """One normalized job posting produced by a miner."""
    company: str
    title: str
    source_url: str          # MUST be the live ATS / career-page URL (ground truth)
    content_hash: str        # hash of normalized core fields -> dedup key
    discovered_at: float     # unix ts when the miner first saw it
    category: Optional[str] = None
    seniority: Optional[str] = None
    skills: List[str] = []
    location: Optional[str] = None
    remote: Optional[bool] = None
    comp: Optional[str] = None
    source: Optional[str] = None        # "greenhouse" | "lever" | "ashby" | ...
    posted_at: Optional[float] = None   # unix ts the source says it was posted


class JobBatchSynapse(_SynapseBase):
    """Validator -> miner request; miner fills `postings` and returns it."""
    # request (set by validator)
    sources: List[str] = []       # optional hint list of boards to cover
    window_hours: int = 24        # recency window of interest
    # response (filled by miner)
    postings: List[Posting] = []

    def deserialize(self) -> List[Posting]:
        return self.postings
