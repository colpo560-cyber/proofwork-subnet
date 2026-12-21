"""PoP miner neuron (skeleton).

Integration: after `git clone latent-to/bittensor-subnet-template`, this replaces
the template's `neurons/miner.py`. The base class, axon wiring, blacklist/priority
scaffolding, and run loop are PROVIDED BY THE TEMPLATE — keep them. Only `forward`
is ours: it returns Postings from extract.py (Maneki).
"""
from __future__ import annotations

from pop.protocol import JobBatchSynapse
from pop.extract import fetch_postings

# from template.base.miner import BaseMinerNeuron   # <-- provided by the template


class Miner:  # TODO: change to  class Miner(BaseMinerNeuron):
    async def forward(self, synapse: JobBatchSynapse) -> JobBatchSynapse:
        # >>> the ONLY custom line: produce verified-ready postings (wire Maneki in extract.py)
        synapse.postings = fetch_postings(synapse.sources, synapse.window_hours)
        return synapse

    # these come from / are overridden on top of the template's base neuron:
    async def blacklist(self, synapse: JobBatchSynapse):
        ...  # TODO: template default is fine to start

    async def priority(self, synapse: JobBatchSynapse):
        ...  # TODO: template default is fine to start


# if __name__ == "__main__":
#     import time
#     with Miner() as miner:          # template context manager runs the axon
#         while True:
#             time.sleep(5)
