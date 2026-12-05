FROM python:3.12-slim-bookworm

# Install Java for PySpark and networking utilities.
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        openjdk-17-jre-headless \
        curl \
        procps \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install Python dependencies.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code.
COPY app ./app

# Start the backend on loopback only.
CMD ["sh", "-c", "exec uvicorn app.main:app --timeout-keep-alive 65 --host 127.0.0.1 --port ${BACKEND_PORT:-8000}"]
