# Sensör imajı (sensor1 / sensor2)
# TASLAK: Kişi 1 compose entegrasyonu için yazdı; Kişi 3 (Zeynep) kontrol edip onaylayacak.
FROM python:3.12.7-slim@sha256:60d9996b6a8a3689d36db740b49f4327be3be09a21122bd02fb8895abb38b50d
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY sensor.py .
ENV PYTHONUNBUFFERED=1
CMD ["python", "sensor.py"]
