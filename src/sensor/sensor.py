import time
import json
from datetime import datetime,timezone
import random
from itertools import count
import os

sayac= count(1)

while(True):
    sensor_veri = {"sensor_id": os.environ.get("SENSOR_ID", "sensor1"),
               "seq":next(sayac) ,
               "sent_at": datetime.now(tz= timezone.utc).isoformat(),
               "value": round(random.uniform(20,26),2)}

    json_string =json.dumps (sensor_veri,default=str)
    print(json_string)
    #sensor_veri["seq"]+=1
    time.sleep(1)
   