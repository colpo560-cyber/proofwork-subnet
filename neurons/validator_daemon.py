"""Always-on Proofwork validator.

A long-running process that, every POP_VAL_INTERVAL seconds:
  1. QUERIES each registered miner (http_auth-signed request to its endpoint),
  2. VERIFIES every returned posting at its LIVE source,
  3. SCORES each miner with pop.reward (§5),
  4. commits weights on-chain with SetWeights (respecting the chain's rate limit).

Run:  PYTHONPATH=/app python /app/neurons/validator_daemon.py

Env:
  POP_VAL_INTERVAL  seconds between scoring rounds        (default: 60)
  POP_MINERS        "uid:url" comma list to query
                    (default: 1:http://127.0.0.1:9000,3:http://127.0.0.1:9001)
"""
import json
import os
import time
import urllib.request

import bittensor as bt
import bittensor.http_auth as ha

from pop.verify import verify_posting
from pop.reward import build_verdicts, score_miner, compute_weights
from pop.protocol import Posting

NETUID = 732
INTERVAL = int(os.getenv("POP_VAL_INTERVAL", "60"))
MINERS = os.getenv("POP_MINERS", "1:http://127.0.0.1:9000,3:http://127.0.0.1:9001")
REWARD_MODE = os.getenv("POP_REWARD_MODE", "jobs")   # jobs | discovery

val_w = bt.wallet(name="validator", hotkey="default")
sub = bt.Subtensor(network="test")


def _log(msg):
    print(f"[validator] {time.strftime('%H:%M:%S')} {msg}", flush=True)


def hotkey_of(uid):
    """Resolve a UID -> hotkey ss58 from the chain, with a wallet fallback for our demo miners."""
    try:
        v = sub.query(("SubtensorModule", "Keys"), [NETUID, int(uid)])
        return str(v)
    except Exception:
        fallback = {1: ("miner", "default"), 3: ("miner", "cheater")}
        if int(uid) in fallback:
            name, hk = fallback[int(uid)]
            return bt.wallet(name=name, hotkey=hk).hotkey.ss58_address
        raise


def parse_miners():
    out = []
    for item in MINERS.split(","):
        uid_s, url = item.split(":", 1)
        uid = int(uid_s)
        out.append((uid, url.strip(), hotkey_of(uid)))
    return out


def query(url, miner_hk):
    hdrs = ha.sign(val_w, method="GET", path="/jobs", body=b"", receiver_ss58=miner_hk)
    req = urllib.request.Request(url.rstrip("/") + "/jobs", headers=hdrs)
    return json.loads(urllib.request.urlopen(req, timeout=25).read())


def round_once(miners):
    submissions = {}
    for uid, url, hk in miners:
        try:
            resp = query(url, hk)
            submissions[uid] = [Posting(**d) for d in resp["postings"]]
            _log(f"queried UID {uid} @ {url} -> {len(submissions[uid])} postings [{resp.get('auth')}]")
        except Exception as e:
            submissions[uid] = []
            _log(f"query UID {uid} @ {url} FAILED: {type(e).__name__}: {str(e)[:70]}")

    verdicts = build_verdicts(submissions, verify_posting, lambda x: x)
    scores = {uid: score_miner(v) for uid, v in verdicts.items()}
    weights = compute_weights(scores)

    board = "  ".join(f"UID{uid} {scores[uid]:+.2f}->{weights[uid]*100:.0f}%" for uid in scores)
    _log(f"scored (verified at source): {board}")

    uids = list(scores.keys())
    w = [weights[u] for u in uids]
    try:
        r = sub.execute(bt.SetWeights(netuid=NETUID, uids=uids, weights=w), val_w)
        _log(f"SetWeights {uids} {[round(x,2) for x in w]} -> {getattr(r, 'success', r)} "
             f"{(getattr(r, 'message', '') or '')[:60]}")
    except Exception as e:
        _log(f"SetWeights skipped ({type(e).__name__}: {str(e)[:70]}) — likely rate limit, retry next round")


def round_discovery(miners):
    """Reward miners by their DISCOVERY contribution: how many real, novel boards each first-found
    in the shared coverage network. Submitting is the miner's job; coverage = union over miners."""
    from pop.network import load_coverage, coverage_summary
    cov = load_coverage()
    contrib = {}
    for meta in cov.values():
        contrib[meta["found_by"]] = contrib.get(meta["found_by"], 0) + 1
    scores = {uid: float(contrib.get(hk, 0)) for uid, url, hk in miners}
    weights = compute_weights(scores)
    s = coverage_summary()
    board = "  ".join(f"UID{uid}:{int(scores[uid])}boards->{weights[uid]*100:.0f}%" for uid in scores)
    _log(f"network coverage {s['boards']} boards · contribution-weighted: {board}")

    uids = list(scores.keys())
    w = [weights[u] for u in uids]
    try:
        r = sub.execute(bt.SetWeights(netuid=NETUID, uids=uids, weights=w), val_w)
        _log(f"SetWeights {uids} {[round(x,2) for x in w]} -> {getattr(r, 'success', r)} "
             f"{(getattr(r, 'message', '') or '')[:60]}")
    except Exception as e:
        _log(f"SetWeights skipped ({type(e).__name__}: {str(e)[:70]}) — likely rate limit, retry next round")


def main():
    miners = parse_miners()
    _log(f"watching {len(miners)} miners, interval {INTERVAL}s, reward={REWARD_MODE}: " +
         ", ".join(f"UID{u}" for u, url, _ in miners))
    while True:
        try:
            round_discovery(miners) if REWARD_MODE == "discovery" else round_once(miners)
        except Exception as e:
            _log(f"round error: {type(e).__name__}: {str(e)[:90]}")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
