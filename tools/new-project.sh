#!/bin/sh
# Make a new pedal project from flowerbox.
#
#   tools/new-project.sh <Name> [<parent directory>]
#
# Clones this flowerbox checkout into <parent>/<Name> (default: next to
# flowerbox) with flowerbox as the "flowerbox" remote, sets the Makefile's
# TARGET, replaces the README with tools/templates/README.md, empties
# bench/ (flowerbox's own captures stay in flowerbox), commits, then runs
# tools/setup.sh and make. Pass --no-setup as a third argument to skip the
# last two. See NEW-PROJECT.md.
set -eu

usage() { echo "usage: $0 <Name> [<parent directory>] [--no-setup]" >&2; exit 2; }
[ $# -ge 1 ] || usage
name=$1
case $name in
    ''|*[!A-Za-z0-9_-]*|-*) echo "name must be letters, digits, '-' or '_'" >&2; exit 2 ;;
esac
src=$(cd "$(dirname "$0")/.." && pwd)
parent=${2:-$(dirname "$src")}
setup=yes
[ "${3:-}" = "--no-setup" ] && setup=no
dest=$parent/$name

[ -e "$dest" ] && { echo "$dest already exists" >&2; exit 1; }
if [ -n "$(git -C "$src" status --porcelain --ignore-submodules=dirty)" ]; then
    echo "note: flowerbox has uncommitted changes; they are not carried over" >&2
fi
rev=$(git -C "$src" describe --always --dirty)

echo "== cloning flowerbox $rev into $dest"
git clone -q -o flowerbox "$src" "$dest"
cd "$dest"
git checkout -q -B main

sed -i "s/^TARGET = .*/TARGET = $name/" Makefile
sed -e "s/@NAME@/$name/g" -e "s/@FLOWERBOX_REV@/$rev/g" \
    -e "s/@DATE@/$(date +%Y-%m-%d)/g" tools/templates/README.md > README.md
# bench/: keep MANIFEST.md's preamble (everything before the first "## ")
git ls-files -z bench | grep -zv '^bench/MANIFEST.md$' | xargs -0r git rm -q
awk '/^## /{exit} {print}' bench/MANIFEST.md > bench/MANIFEST.md.new
mv bench/MANIFEST.md.new bench/MANIFEST.md
git add -A
git commit -q -m "Start $name from flowerbox $rev

Cloned with tools/new-project.sh: TARGET = $name, fresh README and
empty bench/MANIFEST.md. The firmware is flowerbox's passthrough."

if [ $setup = yes ]; then
    tools/setup.sh
    make -s
fi
echo "== $dest is ready (remote 'flowerbox' = $src)"
