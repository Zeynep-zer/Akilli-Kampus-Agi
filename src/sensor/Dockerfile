# Sensör imajı (sensor1 / sensor2)
# TASLAK: Kişi 1 compose entegrasyonu için yazdı; Kişi 3 (Zeynep) kontrol edip onaylayacak.
FROM python:3.12.7-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY sensor.py .
ENV PYTHONUNBUFFERED=1
CMD ["python", "sensor.py"]
