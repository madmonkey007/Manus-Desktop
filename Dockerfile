FROM swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/python:3.12-slim-bookworm

WORKDIR /app/OpenManus

# Install system dependencies including X11, VNC, and utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl \
    xvfb \
    x11vnc \
    fluxbox \
    novnc \
    websockify \
    supervisor \
    net-tools \
    procps \
    && rm -rf /var/lib/apt/lists/* \
    && (command -v uv >/dev/null 2>&1 || pip install --no-cache-dir uv)

# Ensure noVNC index file exists
RUN ln -sf /usr/share/novnc/vnc.html /usr/share/novnc/index.html

COPY . .

ENV UV_HTTP_TIMEOUT=600
ENV DISPLAY=:0

RUN uv pip install --system -r requirements.txt

# Install Playwright browsers and dependencies
RUN playwright install --with-deps chromium

# Expose ports: 8001 for App, 6080 for noVNC
EXPOSE 8001 6080

CMD ["/usr/bin/supervisord", "-c", "/app/OpenManus/supervisord.conf"]
