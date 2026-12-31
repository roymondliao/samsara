FROM node@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS base
WORKDIR /opt/checks

# Install apart so the npm cache stays behind and the single COPY below keeps
# the hard link that install.cjs makes instead of storing the Claude binary twice.
FROM base AS cli
RUN npm install --ignore-scripts --no-fund --no-audit --save-exact skills@1.12.2 @anthropic-ai/claude-code@2.1.358 @openai/codex@0.180.0
RUN --network=none node node_modules/@anthropic-ai/claude-code/install.cjs

FROM base
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*
COPY --from=cli /opt/checks /opt/checks
RUN --network=none groupadd --gid 10001 agent \
    && useradd --no-create-home --uid 10001 --gid 10001 --home-dir /home/agent agent \
    && install -d -m 0700 -o agent -g agent /home/agent /auth /work
COPY --from=python:3.14-slim-bookworm@sha256:4d84f2ac464feeb211ba2fdc3e8766446938404b01ab71b16171404119d20b85 /usr/local/ /usr/local/
COPY --from=ghcr.io/astral-sh/uv:0.11.10@sha256:bca7f6959666f3524e0c42129f9d8bbcfb0c180d847f5187846b98ff06125ead /uv /usr/local/bin/uv
RUN --network=none ldconfig && uv venv --offline --python /usr/local/bin/python3.14 .venv
ENV PATH="/opt/checks/.venv/bin:/opt/checks/node_modules/.bin:${PATH}" HOME=/home/agent
WORKDIR /work
USER 10001:10001
