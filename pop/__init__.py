"""Proof-of-Posting (PoP) — verifiable labor-market data subnet.

Package layout:
  protocol.py  -> the synapse miners/validators exchange (JobBatchSynapse, Posting)
  extract.py   -> MINER side: produce Postings (wire Maneki extractors here)
  verify.py    -> VALIDATOR side: verify a Posting against its live source
  reward.py    -> VALIDATOR side: the incentive mechanism (PROPOSAL §5), pure + testable
"""
__version__ = "0.0.1"
