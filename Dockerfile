FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir --upgrade pip setuptools wheel \
    && python -m pip install --no-cache-dir -r requirements.txt


COPY src/ ./src/
COPY models/ ./models/

EXPOSE 8000

# سيتم تحديد أمر التشغيل بعد إضافة FastAPI entrypoint بالتنسيق مع صهيب.
