#!/bin/sh
# One-time setup of a pedal project (flowerbox as its flowerbox/ submodule)
# or of flowerbox itself:
#   1. fetch the submodules: flowerbox (in a pedal), libDaisy and DaisySP,
#   2. build both libraries (in flowerbox/lib/),
#   3. make the Python venv for the bench tools: .venv/ at the project's top.
# Needs arm-none-eabi-gcc, make, git and python3 (docs/flashing.md).
# Safe to run again; run it after an update that changes the
# bench tools' requirements (CHANGES.md says so).
set -eu
fb=$(cd "$(dirname "$0")/.." && pwd)
# The project: the pedal whose submodule this flowerbox is, else flowerbox.
top=$(git -C "$fb" rev-parse --show-superproject-working-tree)
[ -n "$top" ] || top=$fb
cd "$top"

echo "== submodules"
git submodule update --init --recursive

echo "== building libDaisy and DaisySP (a few minutes the first time)"
make -s libs

echo "== bench tools venv ($top/.venv)"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
# Not .venv/bin/pip: that script names the directory the venv was made in,
# so it breaks when the project is moved.
.venv/bin/python -m pip install -q -r "$fb/tools/bench/requirements.txt"

echo "== done: run 'make' to build, see docs/flashing.md to flash"
