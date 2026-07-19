FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for Prophet
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN mkdir app && touch app/__init__.py && pip install --no-cache-dir -e ".[dev]"

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "python -m scripts.seed_db && python -m scripts.ingest_knowledge && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
