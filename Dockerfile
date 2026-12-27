ARG VERSION=0.0.0+local
ARG REVISION=unknown

FROM python:3.15-alpine3.24 AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
# The Python base can lag Alpine security updates. Require the fixed packages.
RUN apk add --no-cache \
    'busybox>=1.37.0-r35' 'busybox-binsh>=1.37.0-r35' 'ssl_client>=1.37.0-r35' \
    'krb5-libs>=1.22.4-r0' 'sqlite-libs>=3.54.1-r1' 'zlib>=1.4-r0' \
    'libcrypto3>=3.5.9-r2' 'libssl3>=3.5.9-r2'
COPY pyproject.toml README.md ./
COPY requirements/runtime.txt requirements/build.txt ./requirements/
COPY src ./src
RUN python -m pip install --require-hashes -r requirements/build.txt \
    && python -m pip download --require-hashes --only-binary=:all: \
       --dest /wheels -r requirements/runtime.txt \
    && python -m pip wheel --no-build-isolation --no-deps --wheel-dir /wheels .

FROM python:3.15-alpine3.24 AS runtime

ARG VERSION
ARG REVISION

LABEL org.opencontainers.image.title="Trading 212 Read-Only MCP Server" \
    org.opencontainers.image.description="Strictly read-only self-hosted Trading 212 MCP server" \
    org.opencontainers.image.source="https://github.com/Nerfagol/trading212-MCP" \
    org.opencontainers.image.url="https://github.com/Nerfagol/trading212-MCP" \
    org.opencontainers.image.revision="${REVISION}" \
    org.opencontainers.image.version="${VERSION}" \
    org.opencontainers.image.licenses="MIT" \
    io.modelcontextprotocol.server.name="io.github.nerfagol/trading212-mcp"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

RUN apk add --no-cache \
    'busybox>=1.37.0-r35' 'busybox-binsh>=1.37.0-r35' 'ssl_client>=1.37.0-r35' \
    'krb5-libs>=1.22.4-r0' 'sqlite-libs>=3.54.1-r1' 'zlib>=1.4-r0' \
    'libcrypto3>=3.5.9-r2' 'libssl3>=3.5.9-r2' \
    && addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app app

COPY --from=builder /wheels /wheels
COPY --from=builder /build/requirements/runtime.txt /tmp/requirements.txt
# Remove pip and its ensurepip bootstrap copy after installing the locked wheels.
RUN python -m pip install --no-index --find-links=/wheels --require-hashes \
       -r /tmp/requirements.txt \
    && python -m pip install --no-index --no-deps --find-links=/wheels trading212-mcp \
    && python -m pip check \
    && python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python*/ensurepip /wheels /tmp/requirements.txt

USER 10001:10001
# Docker publishes this internal listener on the host address selected by Compose.
ENV MCP_LISTEN_HOST=0.0.0.0
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-m", "trading212_mcp.tls"]

CMD ["python", "-m", "trading212_mcp.server"]
