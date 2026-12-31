import paho.mqtt.client as mqtt
import time
import json
from datetime import datetime, timezone
import random
from itertools import count
import os

sensor_id = os.environ.get("SENSOR_ID", "sensor1")
host = os.environ.get("MQTT_HOST", "localhost")
port = int(os.environ.get("MQTT_PORT", "8883"))
qos = int(os.environ.get("MQTT_QOS", "0"))
ca_cert = os.environ.get("MQTT_CA_CERT")
max_messages = int(os.environ.get("MAX_MESSAGES", "0"))  # 0 = sınırsız
parola = os.environ.get(f"{sensor_id.upper()}_PASS")
run_id = os.environ.get("RUN_ID", "manual")

if not parola:
    raise SystemExit(f"{sensor_id.upper()}_PASS ortam değişkeni bulunamadı.")


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Bağlantı sonucu: {reason_code}", flush=True)


client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=sensor_id,   #oturum ayarları sabit kalsın 
    protocol=mqtt.MQTTv5,
)
client.username_pw_set(sensor_id, parola)
client.on_connect = on_connect

if ca_cert:
    client.tls_set(ca_certs=ca_cert)
    client.tls_insecure_set(False)  # Sunucu adı (hostname) doğrulaması aktif

client.connect(host, port,clean_start=True)
client.loop_start()

sayac = count(1)
topic = f"campus/g03/{sensor_id}/temperature"
gonderilen = 0
info = None

try:
    while True:
        
        if sensor_id == "sensor1":
            deger = round(random.uniform(20, 23), 2)
        else:
            deger = round(random.uniform(15, 27), 2)
            
        sensor_veri = {
            "run_id": run_id,
            "sensor_id": sensor_id,
            "seq": next(sayac),
            "sent_at": datetime.now(tz=timezone.utc).isoformat(),
            "value": deger,
        }

        json_string = json.dumps(sensor_veri)
        print(json_string, flush=True)
        info = client.publish(topic, payload=json_string, qos=qos, retain=False)
        gonderilen += 1

        if max_messages and gonderilen >= max_messages:
            break
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    if info is not None:
        info.wait_for_publish(timeout=5)
    client.disconnect()
    client.loop_stop()