FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

ENV PYTHONPATH=/app
ENV HYMN_HOST=0.0.0.0
ENV HYMN_PORT=8006

EXPOSE 8006

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8006/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8006"]
