# Use Python 3.14
FROM python:3.14-slim

# Prevent Python from creating .pyc files
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1


# Set the working directory inside the container
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies
COPY requirements.txt .


# Install Python dependencies
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

# Copy the Django project
COPY . .

# Expose Django's port
EXPOSE 8000

# Start Django
CMD ["gunicorn", "backend.wsgi:application", "--bind", "0.0.0.0:8000", "--timeout", "300"]
