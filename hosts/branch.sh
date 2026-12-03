#!/bin/bash
# Branch PC: route via the branch router, then send "normal office" traffic to HQ forever.
# Every minute it picks a new random rate, so the graphs look alive but stay under capacity.
set -u
ip route replace default via "$GATEWAY"

echo "waiting for HQ ($SERVER) to be reachable over the WAN..."
until ping -c1 -W1 "$SERVER" >/dev/null 2>&1; do sleep 2; done
echo "HQ reachable, starting background traffic"

# Upload: branch -> HQ
( while true; do
    iperf3 -c "$SERVER" -p "$UP_PORT" -t 60 -b "$(( RANDOM % UP_MAX_MBIT + 1 ))M" >/dev/null 2>&1 || sleep 5
  done ) &

# Download: HQ -> branch (-R reverses the direction)
( while true; do
    iperf3 -c "$SERVER" -p "$DOWN_PORT" -R -t 60 -b "$(( RANDOM % DOWN_MAX_MBIT + 1 ))M" >/dev/null 2>&1 || sleep 5
  done ) &

wait
