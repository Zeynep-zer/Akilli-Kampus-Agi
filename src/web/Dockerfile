# Sabit sürüm etiketi (latest yok)
FROM python:3.12.7-slim

WORKDIR /app
COPY app.py .

# Root olmayan kullanıcıyla çalıştır
RUN useradd --no-create-home --uid 10001 web
USER web

ENV PORT=8080 \
    PYTHONUNBUFFERED=1
EXPOSE 8080

CMD ["python", "app.py"]
