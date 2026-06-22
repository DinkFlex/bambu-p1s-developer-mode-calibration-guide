#!/usr/bin/env python3
"""Query Bambu P1S printer status over LAN MQTT/TLS.

Required environment variables:
  BAMBU_HOST
  BAMBU_SERIAL
  BAMBU_ACCESS_CODE

Install dependency:
  python3 -m pip install paho-mqtt
"""

import json
import os
import ssl
import sys
import time

import paho.mqtt.client as mqtt

HOST = os.environ.get("BAMBU_HOST")
SERIAL = os.environ.get("BAMBU_SERIAL")
ACCESS = os.environ.get("BAMBU_ACCESS_CODE")

if not all([HOST, SERIAL, ACCESS]):
    print("Missing BAMBU_HOST, BAMBU_SERIAL, or BAMBU_ACCESS_CODE", file=sys.stderr)
    sys.exit(2)

TOPIC = f"device/{SERIAL}/report"
REQUEST = f"device/{SERIAL}/request"
messages = []


def on_connect(client, userdata, flags, rc, properties=None):
    client.subscribe(TOPIC, qos=0)
    client.publish(REQUEST, json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}), qos=0)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8", "replace"))
    except Exception:
        return
    if "print" in data:
        messages.append(data["print"])
        client.disconnect()


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set("bblp", ACCESS)
client.tls_set(cert_reqs=ssl.CERT_NONE)
client.tls_insecure_set(True)
client.on_connect = on_connect
client.on_message = on_message
client.connect(HOST, 8883, keepalive=10)
client.loop_start()

start = time.time()
while time.time() - start < 15 and not messages:
    time.sleep(0.2)
client.loop_stop()

if not messages:
    print("ERROR: no status received", file=sys.stderr)
    sys.exit(1)

p = messages[0]
summary = {
    "gcode_state": p.get("gcode_state"),
    "print_type": p.get("print_type"),
    "mc_print_stage": p.get("mc_print_stage"),
    "mc_percent": p.get("mc_percent"),
    "nozzle_temp": p.get("nozzle_temper"),
    "nozzle_target": p.get("nozzle_target_temper"),
    "bed_temp": p.get("bed_temper"),
    "bed_target": p.get("bed_target_temper"),
    "speed_percent": p.get("spd_mag"),
    "speed_level": p.get("spd_lvl"),
    "hms": p.get("hms"),
    "last_subtask_name": p.get("subtask_name"),
    "home_flag": p.get("home_flag"),
}
print(json.dumps(summary, indent=2))
