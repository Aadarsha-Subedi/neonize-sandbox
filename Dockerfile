# Multi-stage Dockerfile for Neonize WhatsApp Worker + Django Backend
# Stage 1: Go runtime base (for Neonize library)
FROM golang:1.22-alpine AS go-builder

# Stage 2: Python runtime with Go support
FROM python:3.12-slim

# Install system dependencies including Go runtime
RUN apt-get update && apt-get install -y \
    postgresql-client \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Go from golang image (alternative: install from binary)
COPY --from=go-builder /usr/local/go /usr/local/go
ENV PATH="/usr/local/go/bin:${PATH}"

# Set working directory
WORKDIR /app

# Copy project files
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -e ./backend

# Expose ports for potential future use
EXPOSE 8000

# Set environment
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=config.settings

# Default command (can be overridden in docker-compose)
CMD ["python", "backend/whatsapp_worker.py"]
