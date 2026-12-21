"""TWO miners compete live on netuid 732, scored objectively, weights set on-chain.

  MINER honest  (UID 1, hotkey miner/default) : serves real, fresh, verifiable job postings.
  MINER cheater (UID 3, hotkey miner/cheater) : copies some postings (late finder -> U_DUP)
                                                and fabricates others (dead URLs -> penalty).
  VALIDATOR (hotkey validator/default): http_auth-signs a query to each miner, verifies every
            posting at its LIVE source, scores with pop.reward (§5), normalises to weights, and
            commits them on-chain with SetWeights. The honest miner wins; the cheater earns ~0.

This is the incentive mechanism (the hackathon's 30% criterion) running live, not in a demo.
Run in the worker:  PYTHONPATH=/app python /app/scripts/run_v11_competition.py
"""
import copy
import json
import threading
import time
import http.server
import socketserver
import urllib.request

import bittensor as bt
import bittensor.http_auth as ha

from pop.extract import fetch_postings
from pop.verify import verify_posting
from pop.reward import build_verdicts, score_miner, compute_weights
from pop.protocol import Posting

NETUID = 732
SOURCES = ["lever:binance"]
HONEST_PORT, CHEAT_PORT = 9000, 9001

val_w = bt.wallet(name="validator", hotkey="default")
honest_w = bt.wallet(name="miner", hotkey="default")
cheat_w = bt.wallet(name="miner", hotkey="cheater")
VAL_HK = val_w.hotkey.ss58_address
HONEST_HK = honest_w.hotkey.ss58_address
CHEAT_HK = cheat_w.hotkey.ss58_address
sub = bt.Subtensor(network="test")


def uid_of(hk):
    return int(sub.query(("SubtensorModule", "Uids"), [NETUID, hk]))

HONEST_UID, CHEAT_UID = uid_of(HONEST_HK), uid_of(CHEAT_HK)
print(f"[setup] honest UID={HONEST_UID}  cheater UID={CHEAT_UID}  validator HK={VAL_HK[:10]}…")

# ---------------- build each miner's offering ----------------
real = fetch_postings(SOURCES, 168)[:6]
HONEST_POSTS = [p.model_dump() for p in real]

now = time.time()
cheat = []
# (a) COPY two honest postings, but "found" 60s later -> loses first-finder (U_DUP)
for p in real[:2]:
    d = p.model_dump(); d["discovered_at"] = p.discovered_at + 60.0
    cheat.append(d)
# (b) FABRICATE two postings with dead source URLs -> verify marks not-live -> penalty
for i in range(2):
    cheat.append({
        "company": "binance", "title": f"Ghost Role {i}",
        "source_url": f"https://jobs.lever.co/binance/deadbeef-fake-{i}",
        "content_hash": f"fab{i}", "discovered_at": now,
        "category": None, "seniority": None, "skills": [], "location": None,
        "remote": False, "comp": None, "source": "lever", "posted_at": None,
    })
CHEAT_POSTS = cheat

# ---------------- miner HTTP servers (http_auth verified) ----------------
def make_handler(self_hk, payload):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            try:
                ha.verify(dict(self.headers), b"", method="GET", path=self.path,
                          self_hotkey_ss58=self_hk, require_receiver=True)
                auth = "VERIFIED"
            except Exception as e:
                auth = "unverified(%s)" % type(e).__name__
            out = json.dumps({"auth": auth, "postings": payload}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(out)
    return H

def serve(port, handler):
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        httpd.serve_forever()

ha.configure_verifier(HONEST_HK, trusted_sender_schemes={VAL_HK: 1})
ha.configure_verifier(CHEAT_HK, trusted_sender_schemes={VAL_HK: 1})
threading.Thread(target=serve, args=(HONEST_PORT, make_handler(HONEST_HK, HONEST_POSTS)), daemon=True).start()
threading.Thread(target=serve, args=(CHEAT_PORT, make_handler(CHEAT_HK, CHEAT_POSTS)), daemon=True).start()
time.sleep(1)
print(f"[miners] honest on :{HONEST_PORT} ({len(HONEST_POSTS)} posts)  cheater on :{CHEAT_PORT} ({len(CHEAT_POSTS)} posts)")

# ---------------- validator: query both, verify, score, set weights ----------------
def query(port, miner_hk):
    hdrs = ha.sign(val_w, method="GET", path="/jobs", body=b"", receiver_ss58=miner_hk)
    req = urllib.request.Request(f"http://127.0.0.1:{port}/jobs", headers=hdrs)
    return json.loads(urllib.request.urlopen(req, timeout=25).read())

h_resp = query(HONEST_PORT, HONEST_HK)
c_resp = query(CHEAT_PORT, CHEAT_HK)
print(f"[validator] honest auth={h_resp['auth']} ({len(h_resp['postings'])})  cheater auth={c_resp['auth']} ({len(c_resp['postings'])})")

submissions = {
    HONEST_UID: [Posting(**d) for d in h_resp["postings"]],
    CHEAT_UID:  [Posting(**d) for d in c_resp["postings"]],
}
# validator verifies EVERY posting at its live source (identity sampler = full audit here)
verdicts = build_verdicts(submissions, verify_posting, lambda x: x)
scores = {uid: score_miner(v) for uid, v in verdicts.items()}
weights = compute_weights(scores)

print("\n=== scoreboard (verified at source) ===")
for uid, label in [(HONEST_UID, "honest "), (CHEAT_UID, "cheater")]:
    real_n = sum(1 for v in verdicts[uid] if v.is_real)
    pen = sum(v.penalty for v in verdicts[uid])
    print(f"  UID {uid} {label}: score={scores[uid]:+.3f}  (real {real_n}/{len(verdicts[uid])}, penalties {pen:.1f})  ->  weight {weights[uid]*100:5.1f}%")

# ---------------- commit weights on-chain ----------------
uids = [HONEST_UID, CHEAT_UID]
w = [weights[HONEST_UID], weights[CHEAT_UID]]
print(f"\n[validator] SetWeights uids={uids} weights={[round(x,3) for x in w]} …")
try:
    r = sub.execute(bt.SetWeights(netuid=NETUID, uids=uids, weights=w), val_w)
    print("[validator] SetWeights =>", getattr(r, "success", r), "|", (getattr(r, "message", "") or "")[:140])
except Exception as e:
    print("[validator] SetWeights err:", repr(e)[:200])
