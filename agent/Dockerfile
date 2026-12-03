# Sidecar that shares a router's network namespace:
#  - tc shapes the WAN interfaces to a fixed capacity (so they can saturate)
#  - softflowd turns packets on the WAN interface into NetFlow v9 records
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends softflowd iproute2 \
 && rm -rf /var/lib/apt/lists/*
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
