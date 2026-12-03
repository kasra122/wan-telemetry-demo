#!/bin/sh
# SHAPE        space-separated "interface=Mbit" pairs to rate-limit (egress)
# EXPORT_IFACE interface to watch with softflowd (optional)
# COLLECTOR    host:port of the NetFlow collector (pmacct nfacctd)
set -eu

wait_for_iface() {
  i=0
  until ip link show "$1" >/dev/null 2>&1; do
    i=$((i + 1))
    [ "$i" -gt 60 ] && { echo "interface $1 never appeared" >&2; exit 1; }
    sleep 1
  done
}

for pair in ${SHAPE:-}; do
  iface=${pair%%=*}
  mbit=${pair#*=}
  wait_for_iface "$iface"
  # Token bucket filter: a hard ceiling of $mbit Mbit/s leaving this interface.
  tc qdisc replace dev "$iface" root tbf rate "${mbit}mbit" burst 32kb latency 100ms
  echo "shaped $iface to ${mbit} Mbit/s"
done

if [ -n "${EXPORT_IFACE:-}" ]; then
  wait_for_iface "$EXPORT_IFACE"
  echo "exporting NetFlow v9 for $EXPORT_IFACE to $COLLECTOR"
  # Short timeouts so long-lived flows are reported every ~5 s instead of when they end.
  exec softflowd -d -v 9 -i "$EXPORT_IFACE" -n "$COLLECTOR" \
    -t maxlife=5 -t expint=1 -t general=15 -t tcp=15 -t udp=15
fi

exec sleep infinity
