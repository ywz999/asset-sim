# Stage 1: Build React Frontend
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Stage 2: Python Backend
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Backend Code
COPY . .

# Copy Frontend Build from Stage 1
COPY --from=build /app/build ./static_build

# Environment variables
ENV PORT=8080
ENV DB_FILE_PATH=/mnt/gcs/sa_growth_stocks.db

# We use a script to decide whether to run the Web Server or the Daily Job
# But for simplicity, we'll default to the web server.
# The Cloud Run Job will override the command.
CMD ["python", "gcp_main.py"]