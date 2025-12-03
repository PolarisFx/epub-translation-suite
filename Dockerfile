FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt flask

# Copy application files
COPY app.py .
COPY epub_to_chapters.py .
COPY translate_chapters.py .
COPY templates/ templates/
COPY static/ static/

# Create data directory
RUN mkdir -p /data/uploads /data/chapters /data/translations /data/glossaries

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/')" || exit 1

# Run the application
CMD ["python", "app.py"]