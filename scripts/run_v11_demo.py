"""v11-native live loop on Bittensor testnet (netuid 732).

bittensor v11 removed Synapse/axon/dendrite. This uses the NEW model:
  - MINER: serves real job postings over its own HTTP server (auth = bittensor.http_auth),
           and publishes its endpoint on-chain via the ServeAxon intent.
  - VALIDATOR: http_auth-signs a request, fetches the miner's postings, scores them with
           pop.reward (§5) after verifying at the live source, then sets weights on-chain
           via the SetWeights intent.

Reuses pop/ (transport-agnostic). Run inside the worker:
    PYTHONPATH=/app python /app/scripts/run_v11_demo.py
"""
import json, threading, time, http.server, socketserver, urllib.request

import bittensor as bt
import bittensor.http_auth as ha

from pop.extract import fetch_postings
from pop.verify import verify_posting
from pop.reward import build_verdicts, score_miner
from pop.protocol import Posting

NETUID = 732
PORT = 9000
PATH = "/jobs"
SOURCES = ["lever:binance"]   # one fast board for the demo

miner_w = bt.wallet(name="miner", hotkey="default")
val_w = bt.wallet(name="validator", hotkey="default")
MINER_HK = miner_w.hotkey.ss58_address
VAL_HK = val_w.hotkey.ss58_address
sub = bt.Subtensor(network="test")

# ---------------- MINER: HTTP server serving real postings ----------------
_cache = {}
def get_postings():
    if "p" not in _cache:
        _cache["p"] = [p.model_dump() for p in fetch_postings(SOURCES, 168)[:6]]
    return _cache["p"]

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        auth = "none"
        try:
            caller = ha.verify(dict(self.headers), b"", method="GET", path=self.path,
                               self_hotkey_ss58=MINER_HK, require_receiver=True)
            auth = "VERIFIED sender=" + str(getattr(caller, "hotkey_ss58", "?"))[:10]
        except Exception as e:
            auth = "unverified(%s)" % type(e).__name__
        out = json.dumps({"auth": auth, "postings": get_postings()}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(out)

def serve():
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        httpd.serve_forever()

# configure http_auth to trust the validator hotkey as a sr25519 sender
ha.configure_verifier(MINER_HK, trusted_sender_schemes={VAL_HK: 1})

threading.Thread(target=serve, daemon=True).start()
time.sleep(1)
print("[miner] HTTP up on 127.0.0.1:%d  hotkey=%s" % (PORT, MINER_HK))

# publish endpoint on-chain (ServeAxon intent)
try:
    r = sub.execute(bt.ServeAxon(netuid=NETUID, ip="127.0.0.1", port=PORT), miner_w)
    print("[miner] ServeAxon published:", getattr(r, "success", r))
except Exception as e:
    print("[miner] ServeAxon skipped:", repr(e)[:140])

# ---------------- VALIDATOR: sign -> query -> score -> set weights ----------------
hdrs = ha.sign(val_w, method="GET", path=PATH, body=b"", receiver_ss58=MINER_HK)
req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, PATH), headers=hdrs)
resp = json.loads(urllib.request.urlopen(req, timeout=25).read())
print("[validator] miner auth:", resp["auth"], "| received", len(resp["postings"]), "postings")
for d in resp["postings"][:3]:
    print("   -", d["company"], "|", d["title"], "|", d["source_url"])

postings = [Posting(**d) for d in resp["postings"]]
verdicts = build_verdicts({0: postings}, verify_posting, lambda x: x[:3])
score = score_miner(verdicts[0])
print("[validator] verified-at-source + scored (pop §5): score =", round(score, 3))

# find miner uid on the subnet
try:
    uid = int(sub.query(("SubtensorModule", "Uids"), [NETUID, MINER_HK]))
    print("[validator] miner uid on netuid %d = %d" % (NETUID, uid))
except Exception as e:
    uid = None
    print("[validator] uid lookup err:", repr(e)[:120])

# set weights on-chain
if uid is not None:
    try:
        r = sub.execute(bt.SetWeights(netuid=NETUID, uids=[uid], weights=[1.0]), val_w)
        print("[validator] SetWeights =>", getattr(r, "success", r), "|", (getattr(r, "message", "") or "")[:110])
    except Exception as e:
        print("[validator] SetWeights err:", repr(e)[:170])
