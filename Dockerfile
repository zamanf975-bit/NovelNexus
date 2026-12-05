# Minimal, reliable image for the NovelNexus FastAPI backend and Streamlit frontend.
# AI dependencies (CrewAI/ChromaDB/FastEmbed) are intentionally NOT bundled; see
# README "Docker deployment" for the optional host-Ollama setup.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# build-essential covers any source builds (e.g. argon2-cffi); curl is used by
# the backend healthcheck. Both are removed from the final layer caches.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl \
    && rm -rf /var/lib/apt/lists/*

# Install core dependencies first so this layer is cached independently of code.
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy the application (see .dockerignore: no .env, .venv, caches, or runtime data).
COPY . .

EXPOSE 8000

# Default command runs the API only. docker-compose overrides this to run
# "alembic upgrade head" first so a fresh database reaches the latest schema.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]