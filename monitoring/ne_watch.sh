#!/usr/bin/env bash
# node_exporter 200 disinda bir kod dondugunde bir kez kanit toplar ve cikar.
out=/home/scura/ne_snapshot_$(date +%F_%H%M).txt
while sleep 60; do
  code=$(curl -s -m 5 -o /dev/null -w '%{http_code}' 127.0.0.1:9100/metrics)
  [ "$code" = 200 ] && continue
  PID=$(pgrep -x node_exporter)
  { date -Is; echo "code=$code pid=$PID"
    ps -L -o tid,stat,wchan:32 -p "$PID"                      # TUM durumlar, sadece D degil
    cat /proc/"$PID"/task/*/stack 2>/dev/null | sort | uniq -c | sort -rn | head -30
    docker logs --since 30m node-exporter 2>&1 | tail -300
  } > "$out"
  echo "kanit: $out"; break
done
