#!/bin/sh
# keeps the sweep's key proxy up: every 10 s, if 127.0.0.1:47641 does not answer, log the outage and start it again
# through the nova-secrets CLI (the key goes only into the proxy's own process, as with the first start).
cd /Users/alice/NexusWorkspaces/rowan/work/perfect-100/sweep || exit 2
while [ ! -f private/watchdog.stop ]; do
  if ! curl -s -m 10 -o /dev/null http://127.0.0.1:47641/p100/spend; then
    echo "$(date -u +%FT%TZ) $(date +%s) proxy down; restarting" >> ledger/outages.log
    /Users/alice/.local/bin/nova-secrets exec --store /Users/alice/.local/share/nova/secrets --as coordinator \
      --key /Users/alice/.config/nova-secrets/coordinator.key --sops /opt/homebrew/bin/sops --only DEEPSEEK_API_KEY -- \
      /opt/homebrew/bin/python3 private/p100meter.py --port 47641 --token-file private/proxy.token \
      --ledger ledger/spend.jsonl --ceiling 45 --margin 3 --detach >> ledger/outages.log 2>&1
    echo "$(date -u +%FT%TZ) $(date +%s) restart exit $?" >> ledger/outages.log
  fi
  sleep 10
done
