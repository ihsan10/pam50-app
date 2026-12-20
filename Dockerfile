# Backend image. Build from the repo root: docker build -t pam50-api .
FROM python:3.12-slim

# model.py looks for ../model_bundle next to the backend folder,
# so the image keeps the same layout as the repo: /app/backend and /app/model_bundle.
WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend backend
COPY model_bundle model_bundle

# Run as a normal user, not root.
RUN useradd --create-home appuser
USER appuser

WORKDIR /app/backend
EXPOSE 8000

# Hosts set PORT; 8000 is the default for local runs.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
