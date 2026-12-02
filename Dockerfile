FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates libatomic1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt && python -m playwright install --with-deps chromium
COPY . .
RUN chmod +x scripts/*.sh && mkdir -p /data/cache /data/backups
ENV GBP_MONITOR_DATA_DIR=/data
EXPOSE 8518
CMD ["streamlit", "run", "app_v30.py", "--server.address=0.0.0.0", "--server.port=8518"]
