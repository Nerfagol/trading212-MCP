FROM ghcr.io/openai/tunnel-client:0.0.23@sha256:6142bf2ce43d806076f2feaeb1517c526117febd68a6b458b7b9dc9d3225a1b7 AS upstream

FROM alpine:3.25@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc

# The pinned Alpine base can lag security updates.
RUN apk add --no-cache ca-certificates \
    'busybox>=1.38.0-r12' 'busybox-binsh>=1.38.0-r12' 'ssl_client>=1.38.0-r12' \
    'libcrypto3>=3.5.9-r2' 'libssl3>=3.5.9-r2' \
    && addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app app

# The direct OpenAI polling transport needs only this official binary.
# Do not copy the optional cloudflared helper or other upstream image contents.
COPY --from=upstream /usr/bin/tunnel-client /usr/bin/tunnel-client
COPY deploy/qnap/tunnel/supervise.sh /usr/local/bin/tunnel-supervise

LABEL org.opencontainers.image.title="Trading 212 private MCP tunnel" \
    org.opencontainers.image.source="https://github.com/Nerfagol/trading212-MCP" \
    org.opencontainers.image.version="0.0.23"

USER 10001:10001
ENTRYPOINT ["/bin/sh", "/usr/local/bin/tunnel-supervise"]
