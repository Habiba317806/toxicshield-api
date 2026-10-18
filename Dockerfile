FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN useradd -m -u 1000 app
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Only the small ONNX model is shipped (the original PyTorch model is not needed to serve)
COPY main.py classifier.py facebook.py settings.py legal_pages.py ./
COPY toxicshield_onnx/model_int8.onnx toxicshield_onnx/config.json toxicshield_onnx/tokenizer.json \
     toxicshield_onnx/tokenizer_config.json toxicshield_onnx/label_map.json ./toxicshield_onnx/
RUN chown -R app /app
USER app

# Render (and most hosts) pass the port in $PORT
EXPOSE 8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
