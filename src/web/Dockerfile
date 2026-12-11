# Sabit sürüm etiketi (latest yok)
FROM python:3.12.7-slim@sha256:60d9996b6a8a3689d36db740b49f4327be3be09a21122bd02fb8895abb38b50d

WORKDIR /app
COPY app.py .

# Root olmayan kullanıcıyla çalıştır
RUN useradd --no-create-home --uid 10001 web
USER web

ENV PORT=8080 \
    PYTHONUNBUFFERED=1
EXPOSE 8080

CMD ["python", "app.py"]
