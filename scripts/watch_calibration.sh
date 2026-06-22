#!/usr/bin/env bash
set -euo pipefail

for i in {1..60}; do
  out=$(python3 scripts/bambu_status.py)
  state=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("gcode_state"))' <<<"$out")
  ptype=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("print_type"))' <<<"$out")
  subtask=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("last_subtask_name"))' <<<"$out")
  nozzle=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("nozzle_temp"))' <<<"$out")
  target=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("nozzle_target"))' <<<"$out")
  hms=$(python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("hms"))' <<<"$out")

  echo "$(date '+%H:%M:%S') state=$state type=$ptype nozzle=$nozzle target=$target subtask=$subtask hms=$hms"

  if [[ "$state" != "RUNNING" ]]; then
    echo "Calibration no longer RUNNING. Final status:"
    echo "$out"
    exit 0
  fi

  sleep 30
done

echo "Timed out while calibration was still RUNNING" >&2
exit 124
