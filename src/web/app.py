"""Akıllı Kampüs - basit web uygulaması (app1 / app2).

Aynı kod iki örnek olarak çalışır; kimlik INSTANCE_ID ortam değişkeninden gelir.
  GET /        -> örnek kimliği (JSON)
  GET /health  -> 200 {"status": "ok"}
Sadece Python standart kütüphanesi kullanılır (ek paket yok).
"""
import json
import os
import signal
import socket
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INSTANCE_ID = os.environ.get("INSTANCE_ID", "unknown")
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    # Caddy arka uca HTTP/1.1 ile bağlanır; keep-alive için Content-Length şart.
    protocol_version = "HTTP/1.1"

    def _send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "instance": INSTANCE_ID})
        elif self.path == "/":
            self._send_json(200, {
                "instance": INSTANCE_ID,
                "hostname": socket.gethostname(),
                "time": datetime.now(timezone.utc).isoformat(),
            })
        else:
            self._send_json(404, {"error": "not found", "instance": INSTANCE_ID})

    def log_message(self, fmt, *args):
        # Logları stdout'a yaz: `docker compose logs app1` ile görülür (kesinti kanıtı).
        print(f"{datetime.now(timezone.utc).isoformat()} [{INSTANCE_ID}] "
              f"{self.client_address[0]} {fmt % args}", flush=True)


def main():
    # Konteynerde PID 1 olarak çalışınca SIGTERM varsayılan olarak yok sayılır;
    # yakalamazsak `docker stop` 10 sn bekleyip öldürür ve kesinti zamanı kayar.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"{INSTANCE_ID} dinliyor: 0.0.0.0:{PORT}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        print(f"{INSTANCE_ID} kapandı", flush=True)


if __name__ == "__main__":
    main()
