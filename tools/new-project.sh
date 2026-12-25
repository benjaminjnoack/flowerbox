#!/bin/sh
# Make a new pedal project on flowerbox.
#
#   tools/new-project.sh <Name> [<parent directory>] [--no-setup]
#
# Creates <parent>/<Name> (default: next to flowerbox) as a new git
# repository with the files of template/ (Makefile with TARGET = <Name>,
# effect.cpp, README, STATUS.md, CLAUDE.md, LICENSE, .gitignore, an empty
# bench/MANIFEST.md)
# and this flowerbox, at its current commit, as the submodule flowerbox/.
# The submodule's URL is flowerbox's origin, so the pedal clones anywhere;
# that commit must be pushed before anyone else can clone the pedal.
# Commits, then runs tools/setup.sh and make unless --no-setup.
# See NEW-PROJECT.md.
set -eu

usage() { echo "usage: $0 <Name> [<parent directory>] [--no-setup]" >&2; exit 2; }
setup=yes
name=
parent=
for a in "$@"; do
    case $a in
        --no-setup) setup=no ;;
        -*) usage ;;
        *) if [ -z "$name" ]; then name=$a; elif [ -z "$parent" ]; then parent=$a; else usage; fi ;;
    esac
done
case $name in
    ''|*[!A-Za-z0-9_-]*) echo "name must be letters, digits, '-' or '_'" >&2; exit 2 ;;
esac
# -P: the real path, so the default parent is next to flowerbox itself
# even when flowerbox was reached through a symlink.
src=$(cd "$(dirname "$0")/.." && pwd -P)
parent=${parent:-$(dirname "$src")}
dest=$parent/$name

[ -e "$dest" ] && { echo "$dest already exists" >&2; exit 1; }
if [ -n "$(git -C "$src" status --porcelain --untracked-files=no)" ]; then
    echo "note: flowerbox has uncommitted changes; the pedal gets its last commit" >&2
fi
rev=$(git -C "$src" rev-parse --short HEAD)
url=$(git -C "$src" remote get-url origin)
if [ -z "$(git -C "$src" branch -r --contains HEAD 2>/dev/null)" ]; then
    echo "note: flowerbox $rev is not on origin yet: push it before cloning the pedal elsewhere" >&2
fi

echo "== creating $dest on flowerbox $rev"
mkdir -p "$dest"
cd "$dest"
git init -q -b main
cp -R "$src/template/." .
mv PEDAL-CLAUDE.md CLAUDE.md
for f in Makefile README.md STATUS.md; do
    sed -i -e "s/@NAME@/$name/g" -e "s/@FLOWERBOX_REV@/$rev/g" \
        -e "s/@DATE@/$(date +%Y-%m-%d)/g" "$f"
done

# The submodule: cloned from this checkout (no network), then pointed at
# origin so that clones of the pedal fetch it from there.
git -c protocol.file.allow=always submodule add -q "$src" flowerbox
git -C flowerbox checkout -q --detach "$rev"
git config -f .gitmodules submodule.flowerbox.url "$url"
git submodule sync -q
git -C flowerbox remote set-url origin "$url"
git add -A
git commit -q -m "Start $name on flowerbox $rev

Made with flowerbox's tools/new-project.sh: template/ (passthrough
effect.cpp, Makefile with TARGET = $name, README, STATUS.md, CLAUDE.md,
LICENSE, empty bench/MANIFEST.md) and flowerbox $rev as the submodule flowerbox/."

if [ $setup = yes ]; then
    flowerbox/tools/setup.sh
    make -s
fi
echo "== $dest is ready (flowerbox/ = $url at $rev)"
