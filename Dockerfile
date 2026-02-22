FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app files
COPY *.py .

# Don't copy .env or credentials.json (they come from Coolify env vars)

# Set Python to not buffer output (see logs in real-time)
ENV PYTHONUNBUFFERED=1

# Default environment variables (override in Coolify)
ENV SPREADSHEET_NAME="Crypto Price Tracker"
ENV COINS="bitcoin,ethereum,solana"
ENV TIMEZONE="Asia/Kolkata"
ENV ALERT_DROP_THRESHOLD="-5"
ENV ALERT_RISE_THRESHOLD="5"
ENV GOOGLE_SHEETS_CREDENTIALS_FILE="credentials.json"

# Start the scheduler
CMD ["python", "start.py"]
