# Mini Cursor Agent — Sandbox Environment
# Minimal image with Python + Node.js for running user project commands safely

FROM python:3.12-slim

# Install Node.js (LTS)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for safety
RUN useradd -m -s /bin/bash sandbox
USER sandbox

WORKDIR /workspace

# Default: keep container alive for exec commands
CMD ["sleep", "infinity"]
