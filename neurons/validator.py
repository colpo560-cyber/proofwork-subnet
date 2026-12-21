"""PoP validator neuron (skeleton).

Integration: replaces the template's `neurons/validator.py`. The base class,
dendrite/query plumbing, metagraph sync, weight-setting cadence, and run loop are
PROVIDED BY THE TEMPLATE. Our logic = the `forward()` body:
  query miners -> SECRET random sample -> verify at source -> score (§5) -> set weights.
"""
from __future__ import annotations

import random
from typing import Dict, List

from pop.protocol import JobBatchSynapse, Posting
from pop.verify import verify_posting
from pop.reward import build_verdicts, score_miner, compute_weights

SAMPLE_SIZE = 10  # per-miner secret sample; keeps validator verification cost bounded


def secret_sample(posts: List[Posting]) -> List[Posting]:
    """Miners cannot predict which postings get checked -> can't selectively fake."""
    if not posts:
        return []
    return random.sample(posts, min(SAMPLE_SIZE, len(posts)))


# from template.base.validator import BaseValidatorNeuron  # <-- provided by the template


class Validator:  # TODO: change to  class Validator(BaseValidatorNeuron):
    async def forward(self):
        # 1) query a set of miner UIDs (template dendrite helper)
        responses: Dict[int, JobBatchSynapse] = await self.query_miners(
            JobBatchSynapse(window_hours=24)
        )
        submissions = {uid: r.postings for uid, r in responses.items()}

        # 2) secret-sample -> verify at live source -> score (PROPOSAL §5)
        verdicts = build_verdicts(submissions, verify_posting, secret_sample)
        scores = {uid: score_miner(v) for uid, v in verdicts.items()}
        weights = compute_weights(scores)

        # 3) set on-chain weights (template persists + calls subtensor.set_weights)
        self.apply_weights(weights)

    # --- provided / wired via the template base validator (TODO: adapt names) ---
    async def query_miners(self, synapse: JobBatchSynapse) -> Dict[int, JobBatchSynapse]:
        raise NotImplementedError("wire to template dendrite.query over self.metagraph uids")

    def apply_weights(self, weights: Dict[int, float]):
        raise NotImplementedError("map {uid: w} -> template update_scores / set_weights")


# if __name__ == "__main__":
#     import time
#     with Validator() as v:
#         while True:
#             time.sleep(5)
