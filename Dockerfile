FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/user \
    PATH="/home/user/.local/bin:$PATH" \
    HOST=0.0.0.0 \
    PORT=7860 \
    DETECTOR_MODE=local \
    LOCAL_DETECTOR_DEVICE=cpu \
    LOCAL_DETECTOR_WEIGHTS=models/rfdetr_small_hard_frames_v2/weights.pt \
    POSE_MODEL_PATH=models/pose/pose_landmarker_full.task \
    MAX_UPLOAD_BYTES=104857600 \
    HF_HUB_OFFLINE=0 \
    DO_NOT_TRACK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    libgl1 \
    libegl1 \
    libgles2 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /app

COPY --chown=user:user requirements-prod.txt /app/requirements-prod.txt
RUN pip install --no-cache-dir -r /app/requirements-prod.txt

COPY --chown=user:user pyproject.toml serve.py README.md /app/
COPY --chown=user:user src /app/src
COPY --chown=user:user scripts/local_detector_worker.py /app/scripts/local_detector_worker.py
COPY --chown=user:user web /app/web
COPY --chown=user:user reports /app/reports
COPY --chown=user:user demo /app/demo
COPY --chown=user:user models /app/models

RUN mkdir -p /app/outputs/sessions && chown -R user:user /app/outputs

USER user
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=5)"

CMD ["python", "serve.py"]
