#!/bin/sh
# Floods one WAN link with traffic so it hits 100% on the dashboard.
# Usage: ./scripts/saturate.sh [hq-b1|hq-b2] [down|up] [seconds]
set -eu
LINK=${1:-hq-b1}
DIRECTION=${2:-down}
SECONDS_=${3:-120}

case "$LINK" in
  hq-b1) PC=b1-pc; PORT=5205 ;;
  hq-b2) PC=b2-pc; PORT=5206 ;;
  *) echo "link must be hq-b1 or hq-b2" >&2; exit 1 ;;
esac
case "$DIRECTION" in
  down) REVERSE=-R ;;   # HQ sends to the branch
  up)   REVERSE= ;;
  *) echo "direction must be down or up" >&2; exit 1 ;;
esac

# The HQ iperf3 server takes one test at a time, so don't start a second one on the same link.
if docker compose exec -T "$PC" pgrep -f "iperf3 -c .* -p $PORT " >/dev/null 2>&1; then
  echo "A saturation test is already running on $LINK. Wait for it to finish, then try again." >&2
  exit 1
fi

# 4 parallel TCP streams with no rate limit: TCP will grab everything the link has.
docker compose exec -d "$PC" iperf3 -c 10.0.0.10 -p "$PORT" -t "$SECONDS_" -P 4 $REVERSE
echo "Saturating $LINK ($DIRECTION) for ${SECONDS_}s. Watch http://localhost:3001"
