FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Usuario sin privilegios
RUN useradd -m appuser && chown -R appuser /app
USER appuser
# Servidor de produccion (un solo worker para que las metricas no se dividan)
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:5000", "app:app"]
