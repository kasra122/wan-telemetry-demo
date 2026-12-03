# A tiny "office PC": iperf3 to generate traffic, iproute2 to point it at its router.
FROM alpine:3.20
RUN apk add --no-cache iperf3 iproute2 bash iputils
COPY hq.sh branch.sh /scripts/
RUN chmod +x /scripts/*.sh
