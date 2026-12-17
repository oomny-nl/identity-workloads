FROM ghcr.io/spiffe/spire-agent:1.16.1@sha256:9b3cc5ecf69dfb4ae942a5910614600d5ec6aff4a86e1eb71662949bf9a80c7a AS source
FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
COPY --from=source /opt/spire/bin/spire-agent /usr/local/bin/spire-agent
USER 10001
CMD ["sleep", "infinity"]
