FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ARG INSTALL_ML=false
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core libgomp1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/requirements-ml.txt ./requirements-ml.txt
RUN if [ "$INSTALL_ML" = "true" ]; then pip install --no-cache-dir torch==2.6.0 torchvision==0.21.0 --index-url "$TORCH_INDEX" && pip install --no-cache-dir -r requirements-ml.txt; fi
COPY backend ./backend
COPY scripts ./scripts
COPY alembic.ini ./alembic.ini
RUN useradd --create-home topper && mkdir -p data/artifacts data/features data/models && chown -R topper:topper data
USER topper
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
