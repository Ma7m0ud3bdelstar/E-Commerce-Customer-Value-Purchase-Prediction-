
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PYTHONPATH=/app

WORKDIR /app

# Create a non-root application user
RUN groupadd --system app \
    && useradd --system --create-home --gid app app \
    && mkdir -p /app/models /app/app/data /home/app/.streamlit \
    && chown -R app:app /app /home/app

# Install production dependencies
COPY requirements.txt ./

RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy application code and serving data
COPY --chown=app:app app/ ./app/
COPY --chown=app:app src/ ./src/

# Copy only the required regression model and metadata
COPY --chown=app:app models/order_value_regressor.joblib ./models/
COPY --chown=app:app models/order_value_regression_metadata.json ./models/

# Run as non-root user
USER app

EXPOSE 8000 8501

# Default service: FastAPI
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
