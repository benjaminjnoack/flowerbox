#!/bin/sh
# One-time setup of a flowerbox checkout (or a project cloned from it):
#   1. fetch the pinned libDaisy and DaisySP submodules (lib/),
#   2. build both libraries,
#   3. make the Python venv for the bench tools (tools/bench/).
# Needs arm-none-eabi-gcc, make, git and python3 (docs/flashing.md).
# Safe to run again.
set -eu
cd "$(dirname "$0")/.."

echo "== submodules"
git submodule update --init --recursive

echo "== building libDaisy and DaisySP (a few minutes the first time)"
make -s libs

echo "== bench tools venv (.venv)"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/pip install -q -r tools/bench/requirements.txt

echo "== done: run 'make' to build, see docs/flashing.md to flash"
