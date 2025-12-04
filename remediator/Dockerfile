FROM python:3.11-slim

WORKDIR /app

# Install dependencies (assuming shared requirements for now)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Expose port
EXPOSE 8080

# Run the application
CMD ["sh", "-c", "uvicorn remediator.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
