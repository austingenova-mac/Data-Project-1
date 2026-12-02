# Penguin tally ETL pipeline
# Build:      docker build -t penguin-etl .
# Run:        docker run --rm -v "$(pwd)/output:/app/output" penguin-etl
# Run tests:  docker run --rm penguin-etl python -m pytest -v

# 1. Start from a small official Python image
FROM python:3.12-slim

# 2. Don't write .pyc files; print output immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. All work happens in /app inside the container
WORKDIR /app

# 4. Install dependencies first (Docker caches this layer,
#    so rebuilds are fast when only the code changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the code, tests, and sample data into the image
COPY src/ src/
COPY tests/ tests/
COPY data/ data/

# 6. Default command: run the whole pipeline on the sample data.
#    Results go to /app/output, which you mount from your computer.
CMD ["python", "-m", "src.pipeline"]
