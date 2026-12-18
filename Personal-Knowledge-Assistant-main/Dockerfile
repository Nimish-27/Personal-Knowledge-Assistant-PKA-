# Dockerfile for Personal Knowledge Assistant Backend

# Use official Python image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV PIP_NO_CACHE_DIR=off

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    wget \
    git \
    tesseract-ocr \
    libtesseract-dev \
    libleptonica-dev \
    pkg-config \
    poppler-utils \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Install Tesseract language packs
RUN apt-get update && apt-get install -y \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Install frontend dependencies (for production build)
RUN npm install -g npm@latest
WORKDIR /app/frontend
COPY frontend/package.json ./
RUN npm install
RUN npm run build

# Expose ports
EXPOSE 8000

# Set environment variables for production
ENV NODE_ENV=production
ENV API_HOST=0.0.0.0
ENV API_PORT=8000

# Set Python path to include backend directory
ENV PYTHONPATH=/app

# Command to run the application
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]