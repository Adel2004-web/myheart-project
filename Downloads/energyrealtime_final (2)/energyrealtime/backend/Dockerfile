FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Dépendances système minimales (compilation psycopg2, healthcheck curl)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY train.py .
COPY evaluate.py .
COPY manage_models.py .
COPY generate_password_hash.py .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
