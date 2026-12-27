#!/bin/sh
# Releases of a pedal on flowerbox, or of flowerbox itself: docs/releasing.md.
# Run through make (pedal.mk), except `ci`:
#
#   release.sh dist <bin> <TARGET> <version> [lgpl]   (make dist)
#       Puts the files of a release in build/dist/: the .bin under its
#       release name, the licences of what it links, and SHA256SUMS.
#   release.sh tag <X.Y.Z>                            (make release)
#       Checks that this commit can be released, makes the annotated tag
#       vX.Y.Z with its CHANGELOG.md section, and pushes the tag.
#   release.sh ci                                     (GitHub Actions)
#       Builds from clean and, on a version tag, drafts the release.
#   release.sh check <X.Y.Z> <TARGET> <python>        (make release-check)
#       Downloads the draft's files, checks the sums and flashes that .bin.
#
# A release is a program for the Daisy Bootloader (APP_TYPE BOOT_SRAM or
# BOOT_QSPI); an internal-flash build is refused.
set -eu

die() { echo "release: $*" >&2; exit 1; }

fb=$(cd "$(dirname "$0")/.." && pwd)
top=$(git -C "$fb" rev-parse --show-superproject-working-tree)
[ -n "$top" ] || top=$fb
cd "$top"
dist=build/dist

# The CHANGELOG.md section of version $1, without its heading.
changelog() {
    awk -v head="## [$1]" '
        index($0, head) == 1 { on = 1; next }
        on && (/^## / || /^\[[^]]*\]: /) { exit }
        on && (NF || started) { started = 1; print }' CHANGELOG.md
}

need_version() {
    echo "$1" | grep -qxE '(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)' ||
        die "VERSION must be X.Y.Z, e.g. make $2 VERSION=1.0.0"
}

licence() { # <title> <file>
    [ -s "$2" ] || die "licence file $2 is missing"
    printf '\n%s\n%s\n%s\n\n' "$rule" "$1" "$rule"
    cat "$2"
}

licences() { # <TARGET> <version> [lgpl]
    rule=======================================================================
    lib=$fb/lib
    st=$lib/libDaisy/Drivers
    echo "$1 $2: licences of the program and of the libraries linked into it."
    echo "Source, with everything needed to change and rebuild it (LGPL parts"
    echo "included): git clone --recurse-submodules --branch $2 $(repo_url)"
    licence "$1" LICENSE
    [ "$fb" = "$top" ] || licence flowerbox "$fb/LICENSE"
    licence libDaisy "$lib/libDaisy/LICENSE"
    licence "STM32H7xx HAL driver (in libDaisy)" "$st/STM32H7xx_HAL_Driver/LICENSE.md"
    licence "STM32H7xx CMSIS device files (in libDaisy)" "$st/CMSIS-Device/ST/STM32H7xx/LICENSE.md"
    licence "STM32 USB device library (in libDaisy)" \
        "$lib/libDaisy/Middlewares/ST/STM32_USB_Device_Library/LICENSE.md"
    licence "Arm CMSIS and CMSIS-DSP (in libDaisy)" "$st/CMSIS_5/LICENSE.txt"
    licence DaisySP "$lib/DaisySP/LICENSE"
    if [ "${3:-}" = lgpl ]; then
        licence DaisySP-LGPL "$lib/DaisySP/DaisySP-LGPL/LICENSE"
    fi
    licence "newlib (C library)" /usr/share/doc/libnewlib-arm-none-eabi/copyright
}

# The repository's public address, whichever way this clone reaches it.
repo_url() {
    git remote get-url origin |
        sed -e 's|^git@github\.com:|https://github.com/|' -e 's|\.git$||'
}

cmd_dist() { # <bin> <TARGET> <version> [lgpl]
    # The reset vector, the image's second word, says where the program runs.
    case $(od -An -tx4 -j4 -N4 "$1" | tr -d ' ') in
        24*|90*) ;;
        *) die "$1 is not a program for the Daisy Bootloader (APP_TYPE)" ;;
    esac
    name=$2-$3
    rm -rf "$dist"
    mkdir -p "$dist"
    cp "$1" "$dist/$name-seed3-pedal.bin"
    chmod 644 "$dist/$name-seed3-pedal.bin"
    licences "$2" "$3" "${4:-}" >"$dist/$name-licenses.txt"
    (cd "$dist" && sha256sum -- *.bin *.txt >SHA256SUMS)
    echo "== $dist:"
    ls -l "$dist"
}

cmd_tag() { # <X.Y.Z>
    need_version "$1" release
    tag=v$1
    [ "$(git branch --show-current)" = main ] || die "not on main"
    [ -z "$(git status --porcelain)" ] || die "the working tree is not clean"
    git fetch -q --tags origin
    [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] ||
        die "main and origin/main differ: push or pull first"
    if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
        die "$tag exists already; versions never move, take the next one"
    fi
    if [ "$fb" != "$top" ]; then
        fbtag=$(git -C "$fb" describe --tags --exact-match --match 'v[0-9]*' 2>/dev/null) ||
            die "flowerbox/ is not at a flowerbox release: flowerbox/tools/update.sh vX.Y.Z"
        [ -n "$(git -C "$fb" ls-remote origin "refs/tags/$fbtag")" ] ||
            die "flowerbox $fbtag is not on origin"
    fi
    [ -n "$(changelog "$1")" ] || die "CHANGELOG.md has no section \"## [$1] - <date>\""
    { echo "$tag"; echo; changelog "$1"; } | git tag -a "$tag" --cleanup=verbatim -F -
    git push -q origin "refs/tags/$tag" ||
        { git tag -d "$tag" >/dev/null; die "could not push $tag"; }
    echo "== $tag pushed; GitHub Actions is drafting the release: $(repo_url)/actions"
    echo "   next: make release-check VERSION=$1"
}

cmd_ci() {
    git fetch -q --tags --force origin
    git -C "$fb" fetch -q --tags --force origin
    make -s -j"$(nproc)" libs
    make dist
    [ "${GITHUB_REF_TYPE:-}" = tag ] || { echo "== not a tag: no release"; return; }
    tag=$GITHUB_REF_NAME
    need_version "${tag#v}" release
    bin=$(echo "$dist"/*.bin)
    # As "id" will report it: exactly the tag, not -dirty or a commit after.
    arm-none-eabi-strings "$bin" | grep -qxF "$tag" || die "$bin does not report $tag"
    [ -n "$(changelog "${tag#v}")" ] || die "CHANGELOG.md has no section for $tag"
    {
        changelog "${tag#v}"
        cat <<NOTES

## Install

For the Daisy Seed3 in the Seed3 Pedal dev kit. **Disconnect or switch off the amp first**: flashing and restarting can send loud bursts to the output.

1. The Seed3 needs the Daisy Bootloader v6.4 in the "external" version, which takes programs over the kit's own USB-C port. If yours is missing, see [Install it once](https://github.com/benjaminjnoack/flowerbox/blob/main/docs/flashing.md#install-it-once).
2. Connect the kit's own USB-C port (J7), not the Seed3's. Press and release RESET, then tap BOOT while the Seed3's USER LED pulses.
3. Flash with [dfu-util](https://dfu-util.sourceforge.net/):

\`\`\`sh
dfu-util -a 0 -s 0x90040000:leave -d ,0483:df11 -D $(basename "$bin")
\`\`\`

"File downloaded successfully" is what counts; an error after it is normal.

## Source

GitHub's "Source code" archives leave out the submodules, so they don't build. Use:

\`\`\`sh
git clone --recurse-submodules --branch $tag $(repo_url).git
\`\`\`
NOTES
    } >build/release-notes.md
    gh release create "$tag" --draft --verify-tag --title "$tag" \
        --notes-file build/release-notes.md "$dist"/*
    echo "== drafted $tag; next, at the bench: make release-check VERSION=${tag#v}"
}

cmd_check() { # <X.Y.Z> <TARGET> <python>
    need_version "$1" release-check
    tag=v$1
    git rev-parse -q --verify "refs/tags/$tag" >/dev/null || die "there is no tag $tag here"
    # The tests that run next are this checkout's: they must be the tag's.
    [ -z "$(git status --porcelain --untracked-files=no)" ] &&
        git diff --quiet "$tag" -- . ':!bench' ':!*.md' ||
        die "this checkout differs from $tag: git switch --detach $tag (and git submodule update)"
    echo "== waiting for the release $tag (GitHub Actions takes a few minutes)"
    n=0
    # Files appear one by one, so wait for all three.
    until [ "$(gh release view "$tag" --json assets -q '.assets | length' 2>/dev/null)" = 3 ]; do
        n=$((n + 1))
        [ $n -lt 90 ] || die "no release $tag with 3 files after 15 minutes: $(repo_url)/actions"
        sleep 10
    done
    dir=build/release-check/$tag
    rm -rf "$dir"
    mkdir -p "$dir"
    gh release download "$tag" -D "$dir"
    (cd "$dir" && sha256sum -c SHA256SUMS)
    bin=$dir/$2-$tag-seed3-pedal.bin
    "$3" "$fb/tools/bench/flash.py" --target "$2" --bin "$bin" -- \
        dfu-util -a 0 -s 0x90040000:leave -d ,0483:df11 -D "$bin"
    PYTHONPATH=$fb/tools/bench "$3" - "$tag" <<'PY'
import sys
from pedal_remote import Pedal
with Pedal() as p:
    line = p.id()
if line.split()[2] != sys.argv[1]:
    sys.exit(f"release: the pedal reports {line!r}, not {sys.argv[1]}")
PY
    echo "== $tag from GitHub is on the board; bench tests next. If they pass, publish with:"
    echo "   gh release edit $tag --draft=false"
}

cmd=${1:-}
[ $# -gt 0 ] && shift
case $cmd in
    dist|tag|ci|check) "cmd_$cmd" "$@" ;;
    *) die "usage: $0 dist|tag|ci|check (docs/releasing.md)" ;;
esac
