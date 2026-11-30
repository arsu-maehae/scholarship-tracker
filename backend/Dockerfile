# The public catalogue API (docs/DEPLOY.md). Build context: backend/
FROM python:3.11-slim

# Public by default: a forgotten host setting must not mount the personal tracker.
ENV APP_MODE=public PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# The host gives the port in PORT. /health is the health check; it does not touch the database.
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
