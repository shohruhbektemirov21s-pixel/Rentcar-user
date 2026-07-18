# Backend image — API (daphne/ASGI), celery worker va celery beat uchun bitta
# image; buyruq docker-compose servislarida almashtiriladi.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# GeoDjango (PostGIS backend) uchun GDAL kutubxonalari. psycopg[binary]
# ishlatilgani uchun kompilyator kerak emas.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gdal-bin \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: ASGI server (REST + WebSocket). Migratsiya compose'da bajariladi.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
