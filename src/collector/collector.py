import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

host = os.environ.get("MQTT_HOST", "localhost")
port = int(os.environ.get("MQTT_PORT", "8883"))
qos = int(os.environ.get("MQTT_QOS", "0"))
ca_cert = os.environ.get("MQTT_CA_CERT")
username = os.environ.get("MQTT_USER", "collector")
parola = os.environ.get("COLLECTOR_PASS")
run_id = os.environ.get("RUN_ID", "manual")
repeat = os.environ.get("REPEAT", "")
profile = os.environ.get("PROFILE", "")
csv_path = Path(os.environ.get("COLLECTOR_OUT", "results/raw/mqtt_log.csv"))

if not parola:
    raise SystemExit("COLLECTOR_PASS ortam değişkeni bulunamadı.")

csv_path.parent.mkdir(parents=True, exist_ok=True)
fieldnames = [
    "run_id",
    "repeat",
    "profile",
    "topic",
    "qos",
    "sensor_id",
    "seq",
    "sent_at",
    "received_at",
    "value",
]

file_exists = csv_path.exists() and csv_path.stat().st_size > 0
csv_file = csv_path.open("a", newline="", encoding="utf-8")
writer = csv.DictWriter(csv_file, fieldnames=fieldnames)

if not file_exists:
    writer.writeheader()
    csv_file.flush()

topics = [
    ("campus/g03/sensor1/temperature", qos),
    ("campus/g03/sensor2/temperature", qos),
]


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe(topics)
    else:
        print(f"Bağlantı başarısız, reason_code={reason_code}", flush=True)


def on_subscribe(client, userdata, mid, reason_code_list, properties):
    print("ABONE_OLDU:", [str(rc) for rc in reason_code_list], flush=True)


def on_message(client, userdata, msg):
    received_at = datetime.now(tz=timezone.utc).isoformat()
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        row = {
            "run_id": run_id,
            "repeat": repeat,
            "profile": profile,
            "topic": msg.topic,
            "qos": msg.qos,
            "sensor_id": data.get("sensor_id", ""),
            "seq": data.get("seq", ""),
            "sent_at": data.get("sent_at", ""),
            "received_at": received_at,
            "value": data.get("value", ""),
        }
    except json.JSONDecodeError:
        row = {
            "run_id": run_id,
            "repeat": repeat,
            "profile": profile,
            "topic": msg.topic,
            "qos": msg.qos,
            "sensor_id": "",
            "seq": "",
            "sent_at": "",
            "received_at": received_at,
            "value": msg.payload.decode("utf-8", errors="replace"),
        }

    writer.writerow(row)
    csv_file.flush()
    print(row)


client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    protocol=mqtt.MQTTv5,
)
client.username_pw_set(username, parola)

if ca_cert:
    client.tls_set(ca_certs=ca_cert)
    client.tls_insecure_set(False)  # Sunucu adı doğrulaması aktif

client.on_connect = on_connect
client.on_message = on_message
client.on_subscribe = on_subscribe

client.connect(host, port,clean_start=True)

try:
    client.loop_forever()
except KeyboardInterrupt:
    pass
finally:
    client.disconnect()
    csv_file.close()