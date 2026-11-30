#!/bin/bash
# Exits (waking Claude) when new alerts arrive or the watcher stops. Batches alerts for 60s,
# or up to 15 minutes when they are all headlines: those only get direction calls, never money,
# and the same story arrives from many outlets over several minutes. A post or price alert
# arriving during that wait ends it straight away.
cd "$(dirname "$0")/paper"
touch alerts.jsonl
start=$(wc -l < alerts.jsonl)
only_news() { ! tail -n +"$((start + 1))" alerts.jsonl | grep -qv '"kind": "news:'; }
# usage saver (Nov 25): headlines scored below 4 never wake Claude; they wait for the scheduled checks
# posts with no market keywords (score 1) also wait for the scheduled checks
# weekend (Fri 17:00 to Sun 18:00 ET): nothing trades, so headlines never wake Claude; the 9pm check reads them
# after the close and overnight (16:00 to 09:00 ET) too: options only trade 9:30-16:00, and the 9am check reads overnight headlines
closed() { d=$(TZ=America/New_York date +%u); h=$((10#$(TZ=America/New_York date +%H))); [ "$d" -ge 6 ] || { [ "$d" = 5 ] && [ "$h" -ge 17 ]; } || [ "$h" -ge 16 ] || [ "$h" -lt 9 ]; }
urgent() { tail -n +"$((start + 1))" alerts.jsonl | grep -v '"kind": "news:' | grep -v '"kind": "post", "score": 1,' | grep -q . || { ! closed && tail -n +"$((start + 1))" alerts.jsonl | grep -q '"score": [4-9]'; }; }
while true; do
  now=$(wc -l < alerts.jsonl)
  if [ "$now" -gt "$start" ] && urgent; then
    sleep 60
    waited=60
    while only_news && [ "$waited" -lt 900 ]; do sleep 15; waited=$((waited + 15)); done
    echo "NEW ALERTS:"; tail -n +"$((start + 1))" alerts.jsonl
    exit 0
  fi
  if [ ! -f watcher.heartbeat ] || [ $(( $(date +%s) - $(stat -c %Y watcher.heartbeat) )) -gt 300 ]; then
    echo "WATCHER DOWN: no heartbeat for 5+ minutes"; tail -5 watcher.log; exit 1
  fi
  sleep 15
done
