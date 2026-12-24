#!/bin/bash
# Writes the three boards from main/board.json, then runs KiCad's design rule check on each.
# PARITY=1 also compares the boards with the schematics.
P=$(cd "$(dirname "$0")/.." && pwd)
kicad() { c=$1; shift; flatpak run --filesystem="$P" --command="$c" org.kicad.KiCad "$@"; }
LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

for b in main overlay_top overlay_under; do
    mkdir -p "$P/hardware/$b"
    printf '(fp_lib_table\n  (version 7)\n  (lib (name "frontfold")(type "KiCad")(uri "${KIPRJMOD}/../lib/frontfold.pretty")(options "")(descr "FrontFold parts"))\n)\n' >"$P/hardware/$b/fp-lib-table"
done

for script in make_lib.py build_main.py; do
    kicad python3 "$P/hardware/$script" >"$LOG" 2>&1 || { cat "$LOG"; exit 1; }
    grep -vE '^$|memory leak' "$LOG" | tail -25
done

for b in main overlay_top overlay_under; do
    cp "$P/hardware/rules.kicad_dru" "$P/hardware/$b/$b.kicad_dru"
    rm -f "$P/hardware/$b/drc.json"
    kicad kicad-cli pcb drc --refill-zones --save-board ${PARITY:+--schematic-parity} --format json --severity-all \
        -o "$P/hardware/$b/drc.json" "$P/hardware/$b/$b.kicad_pcb" >/dev/null 2>&1 &
done
wait
for b in main overlay_top overlay_under; do [ -s "$P/hardware/$b/drc.json" ] || { echo "no design rule report for $b"; exit 1; }; done
