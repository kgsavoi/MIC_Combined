FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data/uploads /app/data/outputs

CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-8080} --timeout ${GUNICORN_TIMEOUT:-180} app:app"]
