# Contributing

## Scope

This repository holds original source only. Do not contribute proprietary or third-party material such as vendor CAD, fonts, logos or datasheet extracts; inputs of that kind are fetched at build time and listed in a lock file.

The library is built in two flavors. The free one, the default, uses openly licensed inputs only, listed in `assets.lock`. The nonfree one adds the overlay in [nonfree/](nonfree/README.md), whose inputs in `nonfree/assets.lock` no open license covers. Everything that names or reads a nonfree input goes into `nonfree/`, and the free build must work with that directory deleted.

Footprint and symbol output is deterministic: rebuilds must be byte-identical, and items are written in the order KiCad saves them. A footprint already placed in a PCB must be deleted and re-created to pick up pad or net changes, so call such changes out in the pull request.

## Building

See [docs/BUILD.md](docs/BUILD.md) for the requirements, targets, flavors and fetching of inputs.

## Adding a module

A new module must build with `make` and `make FLAVOR=nonfree`, and pass `make check` and `make klc`, without changes to `tools/`. [docs/MODULES.md](docs/MODULES.md) gives the steps and describes `module.json`.

## Running CI checks locally

There are no unit tests. CI runs these jobs on every pull request, so running them first is optional: `build` packages the library, checks it and renders the images, `lint` checks the source files, `klc` runs the KiCad Library Convention checks, and `title` checks the pull request title. To catch failures before pushing:

```
make venv
make package
make pcm
make check CHECK_STEP=1
make repro
make render KICAD_CLI="$PWD/tools/kicad-cli-docker.sh"
```

These build the free flavor. CI runs them for both, so repeat them with `FLAVOR=nonfree` after a change to a label, a model or `nonfree/`. Its `free-standalone` job deletes `nonfree/` and builds and checks the free flavor from what is left; `build` passes when that job and both flavors pass.

`make repro` builds the library a second time and fails if a file differs. STEP files are compared without their header and the order of the color entries, which change on every run.

On a pull request, `build` also builds the base branch and renders only the modules whose output differs from it: every image when the footprint or its 3D model changed, and only the symbol image when the symbol changed. The job summary lists the changed files with the footprint and symbol diffs. Changes to the render tools, `requirements.txt` or `build.yml` render every module, and a pull request that changes only documentation builds nothing. Pushes to `main` and tags always render every module.

`make lint` runs ruff, shellcheck, actionlint and `tools/repo_check.py`, which rejects third-party file types, home directory paths, broken links in the docs and references to nonfree inputs outside `nonfree/`, and checks the exception table in `docs/KLC.md` against `klc-exceptions.json`. Its tools and those of `make klc` are pinned in `requirements-ci.txt`, which `make venv` installs.

`make klc` fetches [kicad-library-tools](https://gitlab.com/kicad/libraries/kicad-library-tools) into `third_party/klc` at the commit that `KLC_REV` in the Makefile pins. `KLC_DIR=/path/to/kicad-library-tools/library_utils` uses another checkout.

`tools/klc_check.py` accepts the errors listed in `klc-exceptions.json`, each with its reason, and fails on any other error and on a listed exception that no error needs. [docs/KLC.md](docs/KLC.md) describes how the library meets the KLC; after changing `klc-exceptions.json`, update its table with `python tools/klc_check.py --doc docs/KLC.md --write`. For a symbol rule that the checker applies wrongly, `symbol.klc_exceptions` in `module.json` adds the `KLC_<rule>_<pin>` properties that KiCad's own libraries use.

## Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/). Sign off each commit (`git commit -s`). If an AI tool assisted, add an `Assisted-by: <model> <noreply@anthropic.com>` trailer before the `Signed-off-by` trailer.

## Pull requests

Branch from `main`. Pull requests are squash-merged, so the title follows Conventional Commits. Structure the description with the headings `### Problem`, `### Solution`, `### Regression safety` and `### Build-verified` (or `### Bench-tested` for checks done in KiCad), with a few sentences each. All CI jobs must pass.

## Releases

Pushes to `main` publish the renders to GitHub Pages, where the README loads them from. Pushing a `v<major>.<minor>.<patch>` tag builds, for each flavor, the library zip and the package for KiCad's Plugin and Content Manager (PCM), and attaches the four zips and the renders to a draft GitHub Release. The `build`, `lint` and `klc` jobs must pass before anything is published.

The Pages site also serves the PCM repository: `repository.json` and `packages.json`, which `tools/pcm.py` writes from the published releases that have a PCM package. The repository lists two packages, and each release adds a version to both: `com.github.ndoo.iridium-kicad-lib` is the nonfree one, which also holds the versions from before the split, and `com.github.ndoo.iridium-kicad-lib-free` the free one. Publishing a release starts the `pcm` workflow, which runs `build` on `main` to update them. The name, description and license of the packages are in `package/pcm-metadata.json` and `nonfree/package/pcm-metadata.json`, and the text of the zip's `INSTALL.txt` is in `package/INSTALL.txt`.

Every release needs notes; do not leave the body empty. Write them for people who use the library: what was added, any breaking change with the steps to migrate, what changed in existing footprints, symbols and models (and whether a placed footprint has to be re-created), and known issues. Once the run has finished, check that the four zips and the render files are attached to the draft, then publish it with the notes: `gh release edit <tag> --notes-file <file> --draft=false`. Then check that the `build` run on `main` passed and that `packages.json` on the Pages site lists the new version of both packages.
