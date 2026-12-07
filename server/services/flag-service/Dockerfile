FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

ENV PYTHONPATH=/app
ENV FLAG_HOST=0.0.0.0
ENV FLAG_PORT=8005

EXPOSE 8005

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8005/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8005"]
