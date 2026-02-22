FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py .

ENV PYTHONUNBUFFERED=1

# Default env vars (override in Coolify)
ENV SPREADSHEET_NAME="Crypto Price Tracker"
ENV COINS="bitcoin,ethereum,solana"
ENV TIMEZONE="Asia/Kolkata"
ENV ALERT_DROP_THRESHOLD="-5"
ENV ALERT_RISE_THRESHOLD="5"
ENV GOOGLE_SHEETS_CREDENTIALS_FILE="credentials.json"
ENV SCHEDULE_TIMES="09:00"
ENV PORT=8080

EXPOSE 8080

# Health check for Coolify
HEALTHCHECK --interval=60s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

CMD ["python", "start.py"]
