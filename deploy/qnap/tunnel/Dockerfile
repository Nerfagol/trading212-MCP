FROM --platform=$BUILDPLATFORM golang:1.27-alpine@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS builder

WORKDIR /src
ENV GOTOOLCHAIN=local
ADD --checksum=sha256:23a58f5385e044ef91611eb744ac4ea7275e76b1cf8c2de282de1665dc9849be \
    https://codeload.github.com/openai/tunnel-client/tar.gz/refs/tags/v0.0.23 /tmp/client.tar.gz
RUN tar -xzf /tmp/client.tar.gz --strip-components=1

# CVE-2026-97044: x/net v0.64.0 also requires x/sys v0.50.0.
# Keep OpenTelemetry modules aligned for CVE-2026-128085 and CVE-2026-81870.
COPY deploy/qnap/tunnel/updates.sum /tmp/updates.sum
RUN go mod edit -require=golang.org/x/net@v0.64.0 -require=golang.org/x/sys@v0.50.0 \
    -require=go.opentelemetry.io/otel@v1.47.0 \
    -require=go.opentelemetry.io/otel/log@v1.47.0 \
    -require=go.opentelemetry.io/otel/metric@v1.47.0 \
    -require=go.opentelemetry.io/otel/sdk@v1.47.0 \
    -require=go.opentelemetry.io/otel/sdk/metric@v1.47.0 \
    -require=go.opentelemetry.io/otel/trace@v1.47.0 \
    -require=github.com/go-logr/logr@v1.4.4 -require=github.com/stretchr/testify@v1.12.1 \
    && cat /tmp/updates.sum >> go.sum \
    && go mod download \
    && go mod verify

ARG TARGETOS
ARG TARGETARCH
# The full client embeds the release's checked-in admin UI and includes doctor.
RUN --network=none CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH \
    go build -mod=readonly -trimpath -buildvcs=false -o /out/tunnel-client ./cmd/client

FROM alpine:3.25@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc

# The pinned Alpine base can lag security updates.
RUN apk add --no-cache ca-certificates \
    'busybox>=1.38.0-r12' 'busybox-binsh>=1.38.0-r12' 'ssl_client>=1.38.0-r12' \
    'libcrypto3>=3.5.9-r2' 'libssl3>=3.5.9-r2' \
    && addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app app

# Direct polling does not need the optional cloudflared helper.
COPY --from=builder /out/tunnel-client /usr/bin/tunnel-client
COPY --from=builder /src/LICENSE /src/NOTICE /usr/share/licenses/tunnel-client/
COPY deploy/qnap/tunnel/supervise.sh /usr/local/bin/tunnel-supervise

LABEL org.opencontainers.image.title="Trading 212 private MCP tunnel" \
    org.opencontainers.image.source="https://github.com/Nerfagol/trading212-MCP" \
    org.opencontainers.image.description="Rebuilt from OpenAI sources with patched x/net and OpenTelemetry" \
    org.opencontainers.image.version="0.0.23"

USER 10001:10001
ENTRYPOINT ["/bin/sh", "/usr/local/bin/tunnel-supervise"]
