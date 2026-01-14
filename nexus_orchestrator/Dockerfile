# Use a lightweight Python image
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies (if any)
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy Requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Source Code
# We assume the context is the root of the repo, so we copy the modules needed
COPY nexus_orchestrator /app/nexus_orchestrator
COPY genesis_core /app/genesis_core

# Expose Port
EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=5s \
  CMD curl -f http://localhost:8000/health || exit 1

# Run Server
CMD ["uvicorn", "nexus_orchestrator.src.server:app", "--host", "0.0.0.0", "--port", "8000"]