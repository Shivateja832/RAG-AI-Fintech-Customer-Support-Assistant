FROM node:22-alpine AS frontend-build
WORKDIR /workspace/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace \
    STORAGE_DIR=/workspace/backend/storage
WORKDIR /workspace
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt \
    && useradd --create-home --uid 10001 appuser
COPY backend/ ./backend/
COPY evaluation/ ./evaluation/
COPY data/raw/ ./data/raw/
COPY --from=frontend-build /workspace/frontend/dist/ ./frontend/dist/
RUN mkdir -p backend/storage/chroma_db \
    && chown -R appuser:appuser backend/storage
USER appuser
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn backend.app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
