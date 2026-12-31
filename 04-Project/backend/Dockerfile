FROM python:3.12.16-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt && python -m pip check
COPY backend/ ./backend/
COPY engine.py run.json ./
COPY models/ ./models/
COPY data/ ./data/
COPY reports/ ./reports/
USER 10001:10001
EXPOSE 8008
# Disable the optional control socket on the read-only container filesystem.
CMD ["gunicorn", "backend.config.wsgi:application", "--bind", "0.0.0.0:8008", "--workers", "1", "--timeout", "120", "--worker-tmp-dir", "/tmp", "--no-control-socket"]
