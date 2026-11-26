FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace/backend
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision \
    && pip install -r /tmp/requirements.txt
COPY backend/app ./app
COPY models/vision/best.pt /workspace/models/vision/best.pt
RUN groupadd --gid 10001 neurostack \
    && useradd --uid 10001 --gid neurostack --no-create-home --home-dir /data neurostack \
    && install -d -m 0750 -o neurostack -g neurostack /data
ENV DATA_DIR=/data HOME=/data YOLO_CONFIG_DIR=/data/ultralytics WAREHOUSE_OS_OCR_PATH=/data/models
USER neurostack
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--ws-max-size", "16384"]
