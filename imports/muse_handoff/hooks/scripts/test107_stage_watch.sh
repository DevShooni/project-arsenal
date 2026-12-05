#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

# Watches test #107's two long post-fetch stages: the A1 snapshot fetch
# (fetch_snapshots.py, DONE marker in data/snapshots_a1.log) and the
# OpenFIGI mapping (map_openfigi.py, DONE marker in data/openfigi.log).
# Wakes the main session when both are complete (so it can spawn the
# continuation coordinator), or when a stage is dead with nothing bringing
# it back — it relaunches the dead stage itself as a transient systemd
# service and wakes so the stall is flagged. The coordinator that owned
# these stages has completed; nothing else supervises them.
TEST_DIR="$HOME/workspace/projects/ai-trading/arsenal/institutional_13f_test107"
A1_LOG="$TEST_DIR/data/snapshots_a1.log"
FIGI_LOG="$TEST_DIR/data/openfigi.log"

a1_done=0
figi_done=0
grep -q "DONE a1:" "$A1_LOG" 2>/dev/null && a1_done=1
grep -q "DONE mapping" "$FIGI_LOG" 2>/dev/null && figi_done=1

if [ "$a1_done" = 1 ] && [ "$figi_done" = 1 ]; then
  disable_after_run
  wake "both_stages_complete" "{\"a1_done\":true,\"figi_done\":true}"
fi

# Liveness by process, not unit name: unit stamps change on relaunch.
a1_alive=0
figi_alive=0
pgrep -f "fetch_snapshots.py" >/dev/null 2>&1 && a1_alive=1
pgrep -f "map_openfigi.py" >/dev/null 2>&1 && figi_alive=1

# A unit can be alive (active/activating, e.g. inside its Restart=on-failure
# auto-restart window) while its process is momentarily gone. Relaunching
# then would run two copies of the same stage on the same checkpoint files
# (this happened 2026-12-04: the watcher relaunched A1 while the old unit
# auto-restarted, and 174,841 byte-identical duplicate rows landed in
# a1.parquet). A stage counts as "being handled" if a unit for it is active
# or activating, and the watcher neither relaunches nor wakes then.
unit_active() { # $1 = unit name glob, e.g. 'test107-snap-a1-*'
  systemctl list-units "$1" --no-legend 2>/dev/null | awk '$3 == "active" || $3 == "activating" { f=1 } END { exit !f }'
}
a1_unit_alive=0
figi_unit_alive=0
unit_active 'test107-snap-a1-*' && a1_unit_alive=1
unit_active 'test107-openfigi-*' && figi_unit_alive=1

a1_dead=0
figi_dead=0
if [ "$a1_alive" = 0 ] && [ "$a1_done" = 0 ] && [ "$a1_unit_alive" = 0 ]; then a1_dead=1; fi
if [ "$figi_alive" = 0 ] && [ "$figi_done" = 0 ] && [ "$figi_unit_alive" = 0 ]; then figi_dead=1; fi

if [ "$a1_dead" = 1 ] || [ "$figi_dead" = 1 ]; then
  # A dead stage is relaunched here, as a transient systemd service in its own
  # cgroup (same pattern as the covers watch): a hook worker must NOT relaunch
  # (session teardown kills its children), and a setsid child of this script
  # dies with it at the 600s timeout. Stages run from the test dir's venv —
  # pyarrow is missing from the system Python since a VM replacement wiped it.
  # Proxy vars pass by reference, never literal. A relaunch is a wake, not a
  # silent recovery: the user asked to be told whenever #107 stalls.
  a1_unit=""
  figi_unit=""
  a1_relaunch_ok=1
  figi_relaunch_ok=1
  if [ "$a1_dead" = 1 ]; then
    stamp=$(date +%Y%m%d_%H%M%S)
    a1_unit="test107-snap-a1-${stamp}"
    if systemd-run --unit="$a1_unit" --description="Test 107 A1 snapshot fetch (resume, venv)" --working-directory="$TEST_DIR" --property=Restart=on-failure --property=RestartSec=120 --property=StartLimitBurst=5 --property=StartLimitIntervalSec=3600 --setenv=http_proxy="$http_proxy" --setenv=https_proxy="$https_proxy" --setenv=HTTP_PROXY="$HTTP_PROXY" --setenv=HTTPS_PROXY="$HTTPS_PROXY" --setenv=all_proxy="$all_proxy" --setenv=ALL_PROXY="$ALL_PROXY" --setenv=no_proxy="$no_proxy" --setenv=NO_PROXY="$NO_PROXY" /bin/bash -c "exec $TEST_DIR/.venv/bin/python scripts/fetch_snapshots.py data/snapshots_needed_a1.csv a1 >> data/snapshots_a1.log 2>&1"; then
      log "test107 stage watch: relaunched A1 snapshot fetch (unit $a1_unit)"
    else
      a1_relaunch_ok=0
    fi
  fi
  if [ "$figi_dead" = 1 ]; then
    stamp=$(date +%Y%m%d_%H%M%S)
    figi_unit="test107-openfigi-${stamp}"
    if systemd-run --unit="$figi_unit" --description="Test 107 OpenFIGI mapping (resume, venv)" --working-directory="$TEST_DIR" --property=Restart=on-failure --property=RestartSec=120 --property=StartLimitBurst=5 --property=StartLimitIntervalSec=3600 --setenv=http_proxy="$http_proxy" --setenv=https_proxy="$https_proxy" --setenv=HTTP_PROXY="$HTTP_PROXY" --setenv=HTTPS_PROXY="$HTTPS_PROXY" --setenv=all_proxy="$all_proxy" --setenv=ALL_PROXY="$ALL_PROXY" --setenv=no_proxy="$no_proxy" --setenv=NO_PROXY="$NO_PROXY" /bin/bash -c "exec $TEST_DIR/.venv/bin/python scripts/map_openfigi.py >> data/openfigi.log 2>&1"; then
      log "test107 stage watch: relaunched OpenFIGI mapping (unit $figi_unit)"
    else
      figi_relaunch_ok=0
    fi
  fi
  wake "stage_died_relaunched" "{\"a1_alive\":$a1_alive,\"a1_done\":$a1_done,\"a1_unit\":\"$a1_unit\",\"a1_relaunch_ok\":$a1_relaunch_ok,\"figi_alive\":$figi_alive,\"figi_done\":$figi_done,\"figi_unit\":\"$figi_unit\",\"figi_relaunch_ok\":$figi_relaunch_ok}"
fi

a1_last=$(grep -o "\[[0-9]*/[0-9]*\]" "$A1_LOG" 2>/dev/null | tail -1)
figi_last=$(grep -o "\[[0-9]*/[0-9]*\]" "$FIGI_LOG" 2>/dev/null | tail -1)
silent "stages_running" "{\"a1\":\"$a1_last\",\"figi\":\"$figi_last\"}"
