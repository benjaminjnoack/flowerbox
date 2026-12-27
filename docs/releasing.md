# Versions and releases

flowerbox and every pedal are released the same way: a version tag, and a
GitHub release with a `.bin` that can be flashed without building anything.
No `.bin` is ever committed.

## Versions

A version is an annotated git tag `vX.Y.Z` in the project's own repository.
Nothing else holds the number: the build reads it with `git describe`
(`pedal.mk`), and the pedal reports it, with flowerbox's, to `id`
([remote-control.md](remote-control.md#command-convention)):

```text
id daisy-driver v1.0.0 built Dec 27 2026 15:04:05 app=sram flowerbox=v0.1.0
```

| `id` says | The build is |
|-----------|--------------|
| `v1.0.0` | that release |
| `v1.0.0-3-gabc1234` | three commits after it, at abc1234 |
| `…-dirty` | made with uncommitted changes |
| `abc1234` | from before the project's first version |

[Semantic versioning](https://semver.org/), read for a pedal as:

| Part | A pedal | flowerbox |
|------|---------|-----------|
| X | A control does something else, or a remote name is gone | Pedals must change to keep building or working |
| Y | A new feature, or a sound or range that changed | Something added |
| Z | A fix | A fix |

While X is 0, a change of Y may break things too. **A pushed version never
moves.** If one turns out bad, delete its draft and release the next Z.

## Making a release

At the bench, in the standard setup ([testing.md](testing.md)), on `main`:

1. A pedal must be on a released flowerbox: `flowerbox/tools/update.sh v0.1.0`.
2. `make test`, and record it in `STATUS.md`.
3. Give `CHANGELOG.md` a section `## [1.0.0] - YYYY-MM-DD`, written for
   people who play the pedal. It becomes the release notes. Commit and push.
4. `make release VERSION=1.0.0` checks all that, tags the commit and pushes
   the tag. GitHub Actions then builds it from a clean clone and makes a
   **draft** release, which only the repository's owner sees.
5. Before committing anything else, `make release-check VERSION=1.0.0` waits for the draft, downloads it,
   checks the sums, flashes **that** `.bin` and runs the bench tests on it.
   (With later commits to more than `bench/` and Markdown, it asks you to
   check out the tag first.)
6. Play it if anything audible changed since it was last played, following
   "Amp safety" in `CLAUDE.md`.
7. Publish: `gh release edit v1.0.0 --draft=false`. Record it in `STATUS.md`.

| File in the release | What |
|------|------|
| `<TARGET>-v1.0.0-seed3-pedal.bin` | The program, for the Daisy Bootloader ([flashing.md](flashing.md#flash-a-released-bin)) |
| `<TARGET>-v1.0.0-licenses.txt` | The licences of everything linked into it. They ask for this, and DaisySP-LGPL's also asks that people can change and relink the library: the public source at the tag allows that |
| `SHA256SUMS` | Checksums of both |

The work is in `tools/release.sh`; each repository's
`.github/workflows/release.yml` only installs the toolchain and calls it. To
try the build without a tag, start the workflow by hand
(`gh workflow run release.yml`): it keeps the files with the run. `make dist`
makes the same files locally, in `build/dist/`. Internal-flash builds
(`APP_TYPE=BOOT_NONE`) can't be released this way.

## In the Daisy Community Garden

<https://bell.daisy.audio/garden> takes the `.bin` from the GitHub release.
Upload it there by hand, signed in:

| Field on "Edit project" | Value |
|-------|-------|
| Description | The project's `garden/description.md` |
| Files | The release's `.bin`, unchanged |
| Firmware | The same file |
| Flashed to | Daisy bootloader |
| Bootloader | **Daisy bootloader v6.4 · external USB pins · 2 s wait**: the one that uses the kit's J7. The form offers "USB · 2 s wait (default)" first, which uses the Seed3's own USB-C |
| Version, what's new (if asked) | The same number, `1.0.0`, and its `CHANGELOG.md` section |

The names down to Bootloader are from the form itself (user's screenshots,
2026-12-27); the last row is from the garden's release notes and page code
([sources.md](sources.md)).

Both ways the garden offers to flash work (daisy-driver 1.0.0, 2026-12-27, its
`STATUS.md`): `dfu-util`, and its own flasher, which needs Chrome or Edge.
That one also installs the bootloader, over the Seed3's own USB-C, before the
cable moves to J7.
