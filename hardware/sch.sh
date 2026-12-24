#!/bin/bash
# Writes the schematics from main/board.json, exports the netlist and runs KiCad's electrical rule check.
P=$(cd "$(dirname "$0")/.." && pwd)
H=$P/hardware
kicad_cli() { flatpak run --filesystem="$P" --command=kicad-cli org.kicad.KiCad "$@"; }

python3 "$H/build_sch.py" || exit 1
kicad_cli sch export netlist --format kicadsexpr -o "$H/main/main.net" "$H/main/main.kicad_sch" 2>&1 | tail -2
for b in main overlay_top overlay_under; do
    rm -f "$H/$b/erc.json"
    kicad_cli sch erc --format json --severity-all -o "$H/$b/erc.json" "$H/$b/$b.kicad_sch" 2>&1 | tail -1 &
done
wait
for b in main overlay_top overlay_under; do [ -s "$H/$b/erc.json" ] || { echo "no electrical rule report for $b"; exit 1; }; done
