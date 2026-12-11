FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data

WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY extract ./extract
COPY load ./load
COPY warehouse ./warehouse
COPY tests ./tests
COPY analytics ./analytics

CMD ["python", "-m", "extract", "--help"]
