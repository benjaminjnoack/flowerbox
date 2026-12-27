#!/bin/sh
# Move a pedal project to another flowerbox commit (default: the tip of
# flowerbox's origin/main). Run from anywhere inside the pedal:
#
#   flowerbox/tools/update.sh [<flowerbox version or commit>] [--no-commit]
#
# Fetches flowerbox, checks the commit out in flowerbox/, brings libDaisy
# and DaisySP along (rebuilding them if their pins moved), builds the
# pedal, and commits the move with flowerbox's log in the message. Stops
# before changing anything if flowerbox/ has uncommitted changes or
# commits that are not on origin. Read CHANGES.md for anything the pedal
# must follow; the script prints the entries that arrived.
#
# The whole script is one function, so sh has read all of it before the
# checkout replaces this file.
main() {
    set -eu
    commit=yes
    target=
    for a in "$@"; do
        case $a in
            --no-commit) commit=no ;;
            -*) echo "usage: $0 [<flowerbox commit>] [--no-commit]" >&2; exit 2 ;;
            *) target=$a ;;
        esac
    done
    fb=$(cd "$(dirname "$0")/.." && pwd)
    top=$(git -C "$fb" rev-parse --show-superproject-working-tree)
    [ -n "$top" ] || { echo "$fb is not a pedal's flowerbox/ submodule" >&2; exit 1; }
    cd "$top"

    if [ -n "$(git -C flowerbox status --porcelain --untracked-files=no)" ]; then
        echo "flowerbox/ has uncommitted changes: commit and push them first" >&2
        exit 1
    fi
    if [ -n "$(git status --porcelain --untracked-files=no -- . ':!flowerbox')" ]; then
        echo "note: the pedal has uncommitted changes; they are left out of the commit" >&2
    fi

    echo "== fetching flowerbox"
    git -C flowerbox fetch -q --tags origin
    if [ -n "$(git -C flowerbox rev-list HEAD --not --remotes=origin)" ]; then
        echo "flowerbox/ has commits not on origin: push them first" >&2
        exit 1
    fi
    old=$(git -C flowerbox rev-parse --short HEAD)
    new=$(git -C flowerbox rev-parse --short "${target:-origin/main}^{commit}")
    if [ "$old" = "$new" ]; then
        echo "== already on flowerbox $new"
        exit 0
    fi
    # For people: the version (docs/releasing.md), or the commit without one.
    old_v=$(git -C flowerbox describe --tags --match 'v[0-9]*' --always "$old")
    new_v=$(git -C flowerbox describe --tags --match 'v[0-9]*' --always "$new")
    libs_before=$(git -C flowerbox ls-tree HEAD lib/ | sha1sum)
    git -C flowerbox checkout -q --detach "$new"
    git -C flowerbox submodule update --init --recursive -q
    libs_after=$(git -C flowerbox ls-tree HEAD lib/ | sha1sum)

    if [ "$libs_before" != "$libs_after" ]; then
        echo "== libDaisy or DaisySP moved: rebuilding them"
        make -s clean >/dev/null 2>&1 || true
        make -s libs
    fi
    echo "== building"
    make -s

    log=$(git -C flowerbox log --oneline --no-decorate "$old..$new")
    changes=$(git -C flowerbox diff "$old" "$new" -- CHANGES.md | sed -n 's/^+\([^+]\)/\1/p')
    echo "== flowerbox $old_v -> $new_v"
    echo "$log"
    if [ -n "$changes" ]; then
        echo "== new in CHANGES.md (follow these in the pedal):"
        echo "$changes"
    fi

    if [ $commit = yes ]; then
        git add flowerbox
        git commit -q -F - <<MSG
Move to flowerbox $new_v

flowerbox $old_v ($old) to $new_v ($new):
$log
MSG
        # Relink so the binary's "id" names the new commit: the build above
        # ran before it and reports the old one with -dirty (pedal.mk
        # rebuilds version.o every time).
        make -s >/dev/null 2>&1 || { echo "rebuild after the commit failed: run make" >&2; exit 1; }
        echo "== committed and rebuilt as $(git describe --tags --match 'v[0-9]*' --always --dirty);" \
            "flash and check the pedal before relying on it"
    else
        echo "== flowerbox/ moved, not committed (git add flowerbox to keep it)"
    fi
}
main "$@"
exit
