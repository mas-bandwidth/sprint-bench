#!/bin/sh
# Phase dispatch for the vendored trial driver (stage/plan/judge phases are
# selected with SPRINT_BENCH_REFEREE_PHASE). Kept for layout compatibility
# with the staged referee; the local runner invokes trial-driver.py phases
# directly.
exec /usr/bin/env python3 -I "$(dirname "$0")/trial-driver.py"
