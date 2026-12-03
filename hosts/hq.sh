#!/bin/bash
# HQ server: route via the HQ router, then run iperf3 servers.
# 5201-5204 = background traffic from the branches, 5205-5206 = saturation tests.
set -u
ip route replace default via "$GATEWAY"

for port in 5201 5202 5203 5204 5205 5206; do
  ( while true; do iperf3 -s -p "$port" >/dev/null 2>&1; sleep 1; done ) &
done
echo "iperf3 servers listening on 5201-5206"
wait
