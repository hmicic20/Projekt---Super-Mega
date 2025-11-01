# ---- base image ----
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# System deps (po potrebi dodaj git, build-essential, tesseract itd.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Install Python deps first (cache-friendly)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m spacy download en_core_web_lg

# Copy the app
COPY . .

# (opcija) non-root user
# RUN useradd -m appuser && chown -R appuser /app
# USER appuser

EXPOSE 8000

# Default: prod način (bez --reload)
CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]