#!/usr/bin/env python3
"""Start Bambu P1S calibration over LAN MQTT/TLS.

Use only after:
  1. LAN-only Mode is enabled on the printer.
  2. Developer Mode is enabled on the printer.
  3. The chamber/build plate is visibly clear.

Required environment variables:
  BAMBU_HOST
  BAMBU_SERIAL
  BAMBU_ACCESS_CODE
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
CALIBRATION_OPTION = int(os.environ.get("BAMBU_CALIBRATION_OPTION", "14"))

if not all([HOST, SERIAL, ACCESS]):
    print("Missing BAMBU_HOST, BAMBU_SERIAL, or BAMBU_ACCESS_CODE", file=sys.stderr)
    sys.exit(2)

TOPIC = f"device/{SERIAL}/report"
REQUEST = f"device/{SERIAL}/request"
reports = []
connected = []


def summarize(p):
    return {
        "gcode_state": p.get("gcode_state"),
        "print_type": p.get("print_type"),
        "mc_print_stage": p.get("mc_print_stage"),
        "mc_percent": p.get("mc_percent"),
        "nozzle_temp": p.get("nozzle_temper"),
        "nozzle_target": p.get("nozzle_target_temper"),
        "bed_temp": p.get("bed_temper"),
        "bed_target": p.get("bed_target_temper"),
        "hms": p.get("hms"),
        "last_subtask_name": p.get("subtask_name"),
        "command": p.get("command"),
    }


def on_connect(client, userdata, flags, rc, properties=None):
    connected.append(rc)
    client.subscribe(TOPIC, qos=0)
    cmd = {
        "print": {
            "sequence_id": str(int(time.time() * 1000)),
            "command": "calibration",
            "option": CALIBRATION_OPTION,
        }
    }
    client.publish(REQUEST, json.dumps(cmd), qos=0)
    time.sleep(0.2)
    client.publish(REQUEST, json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}), qos=0)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8", "replace"))
    except Exception:
        return
    if "print" in data:
        reports.append(data["print"])
        if len(reports) >= 8:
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
while time.time() - start < 25 and len(reports) < 8:
    time.sleep(0.25)
client.loop_stop()

result = {
    "connected": bool(connected),
    "reports_seen": len(reports),
    "last_reports": [summarize(p) for p in reports[-8:]],
}
print(json.dumps(result, indent=2))

states = {p.get("gcode_state") for p in reports}
if "RUNNING" not in states:
    print("WARNING: calibration did not visibly enter RUNNING state", file=sys.stderr)
    sys.exit(1)
