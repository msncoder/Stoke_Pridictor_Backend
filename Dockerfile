# ──────────────────────────────────────────────────────────────────────────────
# Hugging Face Spaces – FastAPI Backend (Optimized)
# ──────────────────────────────────────────────────────────────────────────────
FROM python:3.10-slim

ENV TF_ENABLE_ONEDNN_OPTS=0
ENV TF_CPP_MIN_LOG_LEVEL=2
# ── System dependencies ───────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        gcc \
        g++ \
        python3-dev \
        libpq-dev \
        libcurl4-openssl-dev \
        libssl-dev \
        chromium \
        chromium-driver \
    && rm -rf /var/lib/apt/lists/*

# ── Non-root user (required by HF) ─────────────────────────────────────────────
RUN useradd -m -u 1000 appuser

WORKDIR /app

# ── Python dependencies ───────────────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chown -R appuser:appuser /app

# ── Environment ───────────────────────────────────────────────────────────────
ENV PORT=7860
ENV TF_CPP_MIN_LOG_LEVEL=2
ENV PYTHONUNBUFFERED=1

# Selenium Chrome paths
ENV CHROME_BIN=/usr/bin/chromium
ENV CHROMEDRIVER_PATH=/usr/bin/chromium-driver

# ── Switch to non-root user ───────────────────────────────────────────────────
USER 1000

# ── Start FastAPI (HF requirement) ─────────────────────────────────────────────
# Use the PORT env var when provided (Render, Heroku, etc.).
# Default to 7860 for Hugging Face Spaces compatibility.
# CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860}"]
CMD ["sh","-c","uvicorn main:app --host 0.0.0.0 --port $PORT"]