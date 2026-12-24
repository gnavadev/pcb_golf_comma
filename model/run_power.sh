#!/bin/bash
# run_power.sh AMPS : voltage drop, heat and current density in the real copper with AMPS on every port.
# Run check.sh once before, it writes the board data this needs.
P=$(cd "$(dirname "$0")/.." && pwd)
PY=${PY:-python3}
T=$(mktemp -d)
trap 'rm -r "$T"' EXIT
export OMP_NUM_THREADS=1
flatpak run --filesystem="$P" --command=python3 org.kicad.KiCad "$P/hardware/dump_copper.py" >"$T/log" 2>&1 || { cat "$T/log"; exit 1; }
nets="VIN GND VBUS1 VBUS2 VBUS3 VBUS4"
for n in $nets; do timeout 60 "$PY" "$P/model/power.py" "$P/hardware/main/copper.json" "$n" "$1" >"$T/$n" 2>&1 & done
wait
for n in $nets; do cat "$T/$n"; done
