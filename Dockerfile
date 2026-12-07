FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY --chmod=u=rwX,go=rX data ./data
COPY alembic.ini .
COPY alembic ./alembic
COPY scripts/migrate.py ./scripts/migrate.py

EXPOSE 10000

ENV PYTHONUNBUFFERED=1

CMD ["sh", "-c", "if [ \"$AUTO_MIGRATE\" = \"true\" ] && [ -n \"$DATABASE_URL\" ]; then python scripts/migrate.py --database-url \"$DATABASE_URL\"; fi && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
