FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Data dir for the SQLite database (mount a volume to persist warns/modlog)
RUN mkdir -p data

CMD ["python", "main.py"]
