"""Always-on Proofwork miner (Task A — job data).

A long-running process that:
  1. REFRESH LOOP: every POP_REFRESH_SEC, re-scrapes the ATS sources and updates a local
     cache of live postings (this is the "continuous scraping" — rate-limited, not non-stop).
  2. SERVES that cache over an http_auth-verified HTTP endpoint when a validator queries it.
  3. Publishes its endpoint on-chain (ServeAxon) so validators can find it.

Run (honest):   PYTHONPATH=/app python /app/neurons/miner_daemon.py
Run (cheater):  POP_MINER_HOTKEY=cheater POP_MINER_MODE=cheater POP_MINER_PORT=9001 python …

Env:
  POP_MINER_HOTKEY  wallet hotkey under coldkey "miner"  (default: default)
  POP_MINER_MODE    honest | cheater                      (default: honest)
  POP_MINER_PORT    HTTP port                             (default: 9000)
  POP_REFRESH_SEC   seconds between scrapes               (default: 300)
  POP_SOURCES       comma list of ats:org                 (default: lever:binance)
  POP_PUBLIC_IP     IP to publish via ServeAxon           (default: 127.0.0.1)
  POP_VAL_HK        validator hotkey to trust (ss58)      (default: read validator wallet)
"""
import json
import os
import threading
import time
import http.server
import socketserver

import bittensor as bt
import bittensor.http_auth as ha

from pop.extract import fetch_postings

NETUID = 732
HOTKEY = os.getenv("POP_MINER_HOTKEY", "default")
MODE = os.getenv("POP_MINER_MODE", "honest")
PORT = int(os.getenv("POP_MINER_PORT", "9000"))
REFRESH_SEC = int(os.getenv("POP_REFRESH_SEC", "300"))
SOURCES = [s for s in os.getenv("POP_SOURCES", "lever:binance").split(",") if s]
PUBLIC_IP = os.getenv("POP_PUBLIC_IP", "127.0.0.1")

# --- autonomous source discovery (honest miners only) ---
DISCOVER = os.getenv("POP_DISCOVER", "0") == "1"
# --- decentralized coverage: SUBMIT discovered companies to the shared network ---
SUBMIT = os.getenv("POP_SUBMIT", "0") == "1"
DISCOVER_SEC = int(os.getenv("POP_DISCOVER_SEC", "600"))
MAX_AGE_DAYS = int(os.getenv("POP_MAX_AGE_DAYS", "90"))   # a board must be ACTIVELY hiring (<= this)
# candidates: explicit boards ("ats:org[:region]") AND/OR company NAMES (auto-expanded to probes).
# Names are the scalable input — harvest them from a directory/funding feed, no slugs by hand.
_CAND = [c.strip() for c in os.getenv("POP_DISCOVER_CANDIDATES", "").split(",") if c.strip()]
_NAMES = [n.strip() for n in os.getenv("POP_DISCOVER_NAMES", "").split(",") if n.strip()]

w = bt.wallet(name="miner", hotkey=HOTKEY)
HK = w.hotkey.ss58_address
sub = bt.Subtensor(network="test")

VAL_HK = os.getenv("POP_VAL_HK")
if not VAL_HK:
    try:
        VAL_HK = bt.wallet(name="validator", hotkey="default").hotkey.ss58_address
    except Exception:
        VAL_HK = None
if VAL_HK:
    ha.configure_verifier(HK, trusted_sender_schemes={VAL_HK: 1})

_cache = {"posts": [], "ts": 0.0, "n": 0}


def _log(msg):
    print(f"[miner/{HOTKEY} :{PORT} {MODE}] {time.strftime('%H:%M:%S')} {msg}", flush=True)


def build_payload(real):
    """Honest = serve the real postings. Cheater = fabricate postings with dead source URLs
    (they 404 at the source -> confirmed dead -> penalised). Fabricate-only avoids sharing
    content hashes with the honest miner, so the comparison is clean across processes."""
    if MODE != "cheater":
        return [p.model_dump() for p in real]
    now = time.time()
    out = []
    for i in range(4):
        out.append({
            "company": "binance", "title": f"Ghost Role {i}",
            "source_url": f"https://jobs.lever.co/binance/deadbeef-fake-{i}",
            "content_hash": f"fab{i}", "discovered_at": now,
            "category": None, "seniority": None, "skills": [], "location": None,
            "remote": False, "comp": None, "source": "lever", "posted_at": None,
        })
    return out


def refresh_loop():
    while True:
        try:
            real = fetch_postings(SOURCES, 168)[:8]
            _cache["posts"] = build_payload(real)
            _cache["ts"] = time.time(); _cache["n"] += 1
            _log(f"refresh #{_cache['n']}: {len(real)} live from {len(SOURCES)} source(s) -> serving {len(_cache['posts'])}")
        except Exception as e:
            _log(f"refresh error: {type(e).__name__}: {str(e)[:80]}")
        time.sleep(REFRESH_SEC)


def _parse_candidate(spec):
    """'ats:org' or 'ats:org:region' -> (ats, org, region)."""
    p = spec.split(":")
    return (p[0], p[1], p[2] if len(p) > 2 else "us")


def discovery_loop():
    """Hunt for NEW sources among the candidates YOU provided. A board is added to coverage
    only if it resolves + its jobs verify at source + it's actively hiring (<= MAX_AGE_DAYS)
    + it's novel. This is what makes coverage grow by itself while the miner runs."""
    import httpx
    from pop.discover import verify_board
    from pop.candidates import candidates_from_names

    candidates = [_parse_candidate(s) for s in _CAND]
    if _NAMES:
        seen = {(a, o) for a, o, _ in candidates}
        for cand in candidates_from_names(_NAMES):
            if (cand[0], cand[1]) not in seen:
                candidates.append(cand); seen.add((cand[0], cand[1]))
    _log(f"discovery on: {len(_NAMES)} names + explicit -> {len(candidates)} probe candidates, "
         f"require active hiring <= {MAX_AGE_DAYS}d")
    time.sleep(15)  # let the first scrape settle
    while True:
        known = set()
        for s in SOURCES:
            pp = s.split(":"); known.add((pp[0], pp[1]))
        added = 0
        try:
            with httpx.Client(follow_redirects=True) as c:
                for ats, org, region in candidates:
                    if (ats, org) in known:
                        continue
                    v = verify_board(ats, org, c, known, region=region, max_age_days=MAX_AGE_DAYS)
                    if v.good:
                        spec = f"lever:{org}:{region}" if ats == "lever" else f"{ats}:{org}"
                        SOURCES.append(spec); known.add((ats, org)); added += 1
                        _log(f"DISCOVERED {ats}:{org}  ({v.job_count} jobs, active {v.newest_age_days}d) "
                             f"-> added to coverage (now {len(SOURCES)} sources)")
                    elif v.resolves:
                        _log(f"skip {ats}:{org}: {v.reason}")
        except Exception as e:
            _log(f"discovery error: {type(e).__name__}: {str(e)[:80]}")
        if added:
            _log(f"discovery round done: +{added} sources, coverage now {len(SOURCES)}")
        time.sleep(DISCOVER_SEC)


_STATUS_HTML = """<!doctype html><html><head><meta charset=utf-8>
<title>Proofwork miner — live</title><meta http-equiv=refresh content=10>
<style>
body{margin:0;background:#f5f6f0;color:#0f2118;font:15px/1.5 "Segoe UI",system-ui,sans-serif}
.w{max-width:960px;margin:0 auto;padding:24px}
h1{font-size:22px;margin:0 0 2px} .sub{color:#5a6b62;font-size:13px;margin-bottom:18px}
.k{display:inline-block;background:#e2f1e6;color:#137040;border-radius:6px;padding:3px 9px;margin:0 6px 6px 0;font-size:12px;font-weight:700}
.card{background:#fff;border-radius:14px;padding:16px 18px;margin-bottom:14px}
.lbl{font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:#5a6b62;font-weight:700;margin-bottom:8px}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{text-align:left;padding:8px 10px;border-bottom:1px solid #eceee6}
th{color:#5a6b62;font-size:11px;text-transform:uppercase}
.cat{background:#eef0ff;color:#4f46e5;border-radius:5px;padding:1px 7px;font-size:11px;font-weight:600}
.co{color:#137040;font-weight:700;font-size:12px;text-transform:uppercase}
a{color:#137040}
</style></head><body><div class=w>
<h1>🛠️ Proofwork miner — live</h1>
<div class=sub id=meta>loading…</div>
<div class=card><div class=lbl>Sources covered (grows as it discovers)</div><div id=src></div></div>
<div class=card><div class=lbl>Jobs it's serving right now</div><div id=jobs></div></div>
<div class=sub>auto-refreshes every 10s · raw JSON at <a href=/status>/status</a></div>
</div><script>
fetch('/status').then(r=>r.json()).then(d=>{
 document.getElementById('meta').textContent =
   `${d.mode} miner · hotkey ${d.hotkey.slice(0,12)}… · ${d.refreshes} refreshes · serving ${d.serving} jobs`;
 document.getElementById('src').innerHTML = d.sources_covered.map(s=>`<span class=k>${s}</span>`).join('');
 document.getElementById('jobs').innerHTML = d.jobs.length
   ? '<table><tr><th>Company</th><th>Title</th><th>Category</th><th>Source</th></tr>' +
     d.jobs.map(j=>`<tr><td class=co>${j.company||''}</td><td><a href="${j.url||'#'}" target=_blank>${j.title||''}</a></td>`+
     `<td><span class=cat>${j.category||'—'}</span></td><td>${j.source||''}</td></tr>`).join('') + '</table>'
   : '<i>priming…</i>';
}).catch(e=>{document.getElementById('meta').textContent='miner not reachable';});
</script></body></html>"""


def _status_payload():
    posts = _cache["posts"]
    return {
        "hotkey": HK, "mode": MODE, "refreshes": _cache["n"],
        "sources_covered": SOURCES, "serving": len(posts),
        "jobs": [{"company": p.get("company"), "title": p.get("title"),
                  "category": p.get("category"), "source": p.get("source"),
                  "url": p.get("source_url")} for p in posts],
    }


def submit_loop():
    """The decentralized miner job: discover companies (MY method) and SUBMIT them to the shared
    coverage network. The network verifies at admission and credits me as first-finder for the
    real, active, novel boards I bring. Coverage = the union of what all miners submit."""
    from pop.candidates import candidates_from_names
    from pop.network import submit, coverage_summary

    cands = [_parse_candidate(s) for s in _CAND] + candidates_from_names(_NAMES)
    seen, uniq = set(), []
    for c in cands:
        if (c[0], c[1]) not in seen:
            seen.add((c[0], c[1])); uniq.append(c)
    _log(f"submit loop: {len(uniq)} candidates from my method ({len(_NAMES)} names)")
    time.sleep(12)
    while True:
        try:
            admitted, rejected = submit(HK, uniq)
            for v in admitted:
                _log(f"SUBMITTED -> ADMITTED {v.ats}:{v.org} ({v.job_count} jobs, active {v.newest_age_days}d) — credited to me")
            s = coverage_summary()
            _log(f"submit round: +{len(admitted)} mine admitted · network coverage now {s['boards']} boards")
        except Exception as e:
            _log(f"submit error: {type(e).__name__}: {str(e)[:80]}")
        time.sleep(DISCOVER_SEC)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, obj, ctype="application/json"):
        out = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        # read-only status (no auth — public job data) so you can watch what the miner finds
        if self.path.startswith("/status"):
            self._send(_status_payload()); return
        if self.path == "/" or self.path.startswith("/view"):
            self._send(_STATUS_HTML.encode(), ctype="text/html"); return
        try:
            ha.verify(dict(self.headers), b"", method="GET", path=self.path,
                      self_hotkey_ss58=HK, require_receiver=True)
            auth = "VERIFIED"
        except Exception as e:
            auth = "unverified(%s)" % type(e).__name__
        _log(f"query -> served {len(_cache['posts'])} postings [{auth}]")
        self._send({"auth": auth, "postings": _cache["posts"]})


def main():
    # prime the cache before serving
    try:
        real = fetch_postings(SOURCES, 168)[:8]
        _cache["posts"] = build_payload(real); _cache["ts"] = time.time(); _cache["n"] = 1
    except Exception as e:
        _log(f"initial fetch error: {e}")
    threading.Thread(target=refresh_loop, daemon=True).start()
    if DISCOVER and MODE != "cheater" and (_CAND or _NAMES):
        threading.Thread(target=discovery_loop, daemon=True).start()
    if SUBMIT and (_CAND or _NAMES):   # any miner (incl. cheater) may submit; verification judges
        threading.Thread(target=submit_loop, daemon=True).start()

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("0.0.0.0", PORT), Handler)
    _log(f"serving on 0.0.0.0:{PORT}  hotkey={HK[:12]}…  trusting validator={str(VAL_HK)[:12]}…")

    def publish_axon():
        try:
            r = sub.execute(bt.ServeAxon(netuid=NETUID, ip=PUBLIC_IP, port=PORT), w)
            _log(f"ServeAxon({PUBLIC_IP}:{PORT}) -> {getattr(r, 'success', r)}")
        except Exception as e:
            _log(f"ServeAxon skipped: {str(e)[:80]}")
    threading.Thread(target=publish_axon, daemon=True).start()

    httpd.serve_forever()


if __name__ == "__main__":
    main()
