import paho.mqtt.client as mqtt
import time
import json
from datetime import datetime,timezone
import random
from itertools import count
import os



sensor_id = os.environ.get("SENSOR_ID", "sensor1")
host = os.environ.get("MQTT_HOST", "localhost")
port = int(os.environ.get("MQTT_PORT", "8883"))
qos = int(os.environ.get("MQTT_QOS", "0"))
ca_cert = os.environ.get("MQTT_CA_CERT")
parola = os.environ.get(f"{sensor_id.upper()}_PASS")

if not parola:
    raise SystemExit(f"{sensor_id.upper()}_PASS ortam değişkeni bulunamadı.")
client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    protocol=mqtt.MQTTv5,
)
client.username_pw_set(sensor_id, parola)

if ca_cert:
    client.tls_set(ca_certs=ca_cert)

client.connect(host, port)
client.loop_start()

sayac = count(1)
topic = f"campus/g03/{sensor_id}/temperature"

try:
    while True:
        sensor_veri = {
            "sensor_id": sensor_id,
            "seq": next(sayac),
            "sent_at": datetime.now(tz=timezone.utc).isoformat(),
            "value": round(random.uniform(20, 26), 2),
        }

        json_string = json.dumps(sensor_veri, default=str)
        print(json_string)
        client.publish(topic, payload=json_string, qos=qos, retain=False)
        time.sleep(1)
except KeyboardInterrupt:
    client.loop_stop()
    client.disconnect()
   