# Deploy — persistent Proofwork neurons (always-on)

Runs the honest miner, the cheater miner, and the validator as **long-running, auto-restarting**
containers on netuid 732. Use this to move from the on-demand laptop demo to a 24/7 host.

## What you need
- A server that's always on, with a **public IP** and the chosen ports reachable
  (a $5/mo VPS — Hetzner/DigitalOcean/Fly — or an existing cloud VM). Docker + compose installed.
- The subnet neurons are **already registered** on 732 (owner 0, miner 1, validator 2, cheater 3),
  so no registration is needed here — only running.

## Wallet keys — security (read this)
At runtime the neurons need only **hotkeys** (to sign queries, ServeAxon and SetWeights) plus the
public **coldkeypub.txt**. They do **NOT** need the private coldkey. So copy to the host ONLY:
```
wallets/miner/hotkeys/default
wallets/miner/hotkeys/cheater
wallets/miner/coldkeypub.txt
wallets/validator/hotkeys/default
wallets/validator/coldkeypub.txt
```
Leave the private `coldkey` files OFF the server. Keep `wallets/` out of git (already gitignored).

## Steps
```bash
# on the server, in the repo root
cd deploy
cp .env.example .env
#   set POP_PUBLIC_IP = the server's external IP
#   POP_VAL_HK is already our validator's ss58
#   put the hotkeys-only wallet tree at ./wallets  (or point WALLET_DIR at it)
docker compose up -d --build
docker compose logs -f            # watch refresh + scoring tick
```
Open the firewall for the miner axon ports (9000, 9001) if validators are remote.

## What you'll see (always-on)
```
miner-honest  | refresh #N: ... live -> serving ...      (periodic scrape)
miner-honest  | query -> served N postings [VERIFIED]    (validator reached it)
validator     | scored: UID1 +2.67->100%  UID3 -8.00->0%
validator     | SetWeights [1,3] -> Success              (periodically, within the rate limit)
```

## Notes
- `POP_REFRESH_SEC` / `POP_VAL_INTERVAL` default to 300s (polite). Lower them to catch new postings
  faster — at the cost of more requests (mind source rate limits).
- One honest miner is the real product miner; the cheater is kept to keep *demonstrating* the
  incentive mechanism on-chain. In a pure production run you'd drop the cheater service.
- GCP VM: same steps on the VM; ensure a firewall rule allows tcp:9000-9001 and the VM has an
  external IP. Don't co-locate with unrelated production workloads if you can avoid it.
