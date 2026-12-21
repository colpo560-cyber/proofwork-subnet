"""Register the second miner hotkey (miner/cheater) on netuid 732 via BurnedRegister.
Burn cost ~0.0005 TAO from the miner coldkey. Run in the worker:
    PYTHONPATH=/app python /app/scripts/register_cheater.py
"""
import inspect
import bittensor as bt

NETUID = 732
sub = bt.Subtensor(network="test")
w = bt.wallet(name="miner", hotkey="cheater")
HK = w.hotkey.ss58_address
print("cheater hotkey:", HK)

# already registered?
try:
    uid = int(sub.query(("SubtensorModule", "Uids"), [NETUID, HK]))
    print(f"already registered as UID {uid} — nothing to do.")
    raise SystemExit(0)
except SystemExit:
    raise
except Exception:
    pass

try:
    print("BurnedRegister signature:", inspect.signature(bt.BurnedRegister))
except Exception as e:
    print("sig introspection failed:", e)

# Build the intent — try the common shapes.
intent = None
for kwargs in ({"netuid": NETUID, "hotkey": HK}, {"netuid": NETUID}):
    try:
        intent = bt.BurnedRegister(**kwargs)
        print("built BurnedRegister with", list(kwargs))
        break
    except Exception as e:
        print("  tried", list(kwargs), "->", type(e).__name__, str(e)[:80])

if intent is None:
    raise SystemExit("could not build BurnedRegister intent")

print("executing BurnedRegister (burn ~0.0005 TAO)…")
r = sub.execute(intent, w)
print("result:", getattr(r, "success", r), "|", (getattr(r, "message", "") or "")[:160])

# confirm
try:
    uid = int(sub.query(("SubtensorModule", "Uids"), [NETUID, HK]))
    print(f"CONFIRMED: cheater now UID {uid} on netuid {NETUID}")
except Exception as e:
    print("post-check uid err:", repr(e)[:120])
