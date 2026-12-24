#!/bin/bash
# Rebuilds FrontFold from its layout file and runs every check. Takes about 20 seconds.
#
# Needs KiCad 10 as a Flatpak (org.kicad.KiCad) with its symbol library, and Python with requirements.txt:
#   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
#   PY=.venv/bin/python bash check.sh
set -uo pipefail
P=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
case "$PY" in */*) PY=$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY") ;; esac
export CHAN=11 DEPTH=32.3 SDCFG=C BRIDGE=1 OMP_NUM_THREADS=1 # the chosen variant of the layout model

LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT
FAILED=0

kicad_python() { flatpak run --filesystem="$P" --command=python3 org.kicad.KiCad "$@"; }
title() { printf '\n== %s\n' "$1"; }
# run PATTERN command... : run it, show the lines that match, stop with the full output if it fails
run() {
    local pattern=$1
    shift
    if ! "$@" >"$LOG" 2>&1; then
        cat "$LOG"
        echo "FAILED: $*"
        exit 1
    fi
    grep -aE "$pattern" "$LOG" | cut -c1-230
}
# expect PATTERN TIMES : the output of the last run must hold this line that many times
expect() {
    [ "$(grep -acE "$1" "$LOG")" = "$2" ] && return
    echo "NOT AS EXPECTED: \"$1\" should appear $2 times"
    FAILED=1
}
cd "$P/model" || exit 1

title "Boards and schematics"
run "NO MATCH" "$PY" to_json.py frozen/board_final_wired.txt ../hardware/main/board.json
run "drawn" bash ../hardware/sch.sh
PARITY=1 run "DIFF|netlist|missing|not in" bash ../hardware/build.sh

title "Overlay sheets: does every joint meet the right pad when the sheet lies face down?"
run "joints|WRONG|OVERLAYS" kicad_python "$P/hardware/check_overlays.py"
expect "^OVERLAYS ok" 1

title "Coverlay: is a foreign trace left bare next to a pad?"
run "^$" kicad_python "$P/hardware/dump_copper.py"
run "^$" kicad_python "$P/hardware/coverlay_pads.py" "$P" "$P/hardware/main/coverlay.json"
run "expansion 0:|clearance:|too close|COVERLAY" "$PY" ../hardware/check_coverlay.py "$P" "$P/hardware/main/coverlay.json"
expect "^COVERLAY ok" 1

title "KiCad: design rules, open connections, schematic parity, electrical rules"
run "." python3 ../hardware/drc_summary.py 5
expect "unconnected 0 \| parity 0 \| *$" 3
run "." python3 ../hardware/erc_summary.py
expect "clean$" 3

title "Connector pins and functions against comma's original netlist"
run "^RESULT" "$PY" trace_check.py
expect "everything agrees" 1

title "Height of every part in the folded stack"
run "^RESULT" "$PY" stack.py
expect "FITS" 1

title "3D assembly: collisions with itself, the mating plugs, the card and the barrel"
run "NO MODEL|EMPTY" "$PY" assembly.py ../hardware/assembly.step
run "pairs" "$PY" check_fit.py
expect " 0 collisions" 3

title "Score, measured by loading the STEP file again"
run "MEASURED" "$PY" measure.py ../hardware/assembly.step
expect "score 2567.5 .* = 7567.5" 1

echo
[ $FAILED = 0 ] && echo "ALL CHECKS PASS" || echo "SOME CHECKS FAILED"
exit $FAILED
