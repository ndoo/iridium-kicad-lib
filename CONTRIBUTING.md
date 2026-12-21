# Contributing

## Scope

This repository holds original source only. Do not contribute proprietary or third-party material such as vendor CAD, fonts, logos or datasheet extracts; inputs of that kind are fetched at build time and listed in a lock file.

The library is built in two flavors. The free one, the default, uses openly licensed inputs only, listed in `assets.lock`. The nonfree one adds the overlay in [nonfree/](nonfree/README.md), whose inputs in `nonfree/assets.lock` no open license covers. Everything that names or reads a nonfree input goes into `nonfree/`, and the free build must work with that directory deleted.

Footprint and symbol output is deterministic: rebuilds must be byte-identical, and items are written in the order KiCad saves them. A footprint already placed in a PCB must be deleted and re-created to pick up pad or net changes, so call such changes out in the pull request.

## Building

See [Build](README.md#build) in the README. `cadquery-ocp` must stay on 7.9.x (see `requirements.txt`).

`make fetch` downloads the inputs in `assets.lock`, trying the mirrors in order and checking every file against its sha256. `make verify` checks the fetched files, and `python tools/fetch.py --check-mirrors` checks every mirror. With `FLAVOR=nonfree` the make targets also cover `nonfree/assets.lock`, and `--lock <file>` adds a lock file to `tools/fetch.py`. CI checks the mirrors that a pull request adds or changes, and a monthly workflow checks all of them and reports failures in an issue labelled `dead-mirror`. `FETCH_UA` sets the download User-Agent, and `FETCH_MIRROR_FIRST=<substring>` tries a matching mirror first.

## Adding a module

A new module must build with `make` and `make FLAVOR=nonfree`, and pass `make check` and `make klc`, without changes to `tools/`. Use an existing module as the starting point:

| Example | Shows |
| --- | --- |
| `modules/9704/` | LGA with its own pad data; model from a shield can and a label (`can+label`), with another can in the nonfree flavor |
| `modules/9604/` | Footprint and model derived from fetched KiCad files (`step-edit`) |
| `modules/9603N/` | Board-to-board connector with footprint variants; model from basic shapes (`parametric`) |
| `modules/9603/` | Module derived from another one (`extends`) |

1. Create `modules/<name>/module.json`; `make check` validates it against `tools/module.schema.json`. Its `name` is the part number and must match the directory. It names the symbol, and `Iridium_<name>` names the footprint and its 3D models. Give it its own `uuid_namespace`, the symbol's pins and layout, and the expected pad, via and pin counts. `symbol.margin_rows` sets the room above and below the pin rows (default 4).
2. Choose one source for the footprint, as described below.
3. Add a `model` section and a `module.mk` with the rule for its 3D model. A footprint loads one model, `Iridium_<name>.step`, which both flavors build under that name: the free one from openly licensed inputs only. Add intermediates to `CANS`. The Makefile gives `module.mk` these helpers:
   - `$(call fp,<name>)` and `$(call step,<name>)`: the paths of the footprint and the model named `Iridium_<name>`.
   - `$(eval $(call fetch-rule,<file under third_party>,<assets.lock entry>))`: fetches one input when a rule depends on its file.
   - `$(call label-rules,<module>)`: the rule for `label.svg` from the flavor's `label.py`; a second argument such as `top bottom` builds `label-<side>.svg` for each side instead. Label generators share helpers in `tools/labellib.py`.
4. For the nonfree flavor, add `nonfree/modules/<name>/label.py`, which imports the layout of the module's own `label.py` and sets the printed label's fonts and marks. A `nonfree/modules/<name>/module.mk` is read before the module's `module.mk` and can set variables that it defines with `?=`, as the 9704 does for its can.
5. Add third-party inputs to `assets.lock` or `nonfree/assets.lock`, and the license of the built files to `package/REUSE.toml`, with the nonfree flavor's additions in `nonfree/package/REUSE.toml`.
6. Add the module to the README: the summary table, a section with the image table, and any new sources under Attribution and license.

### Derived modules

A module that differs from another one only in its texts sets `"extends": "<other module>"` and lists just the values that differ; nested objects are merged. Its symbol is derived from the other module's symbol, and its footprints are drawn from the same data under its own name. `"model": null` marks a module without 3D models: the footprints still name them, as KLC F9.3 asks, but nothing is built, checked or rendered. Its `module.mk` then takes its files out of `STEPS` and `RENDERS`.

### Footprint source

A module has exactly one of these in `module.json`:

- `footprint.pads`: the module's own `pads.json`, drawn with pin 1 at the top left. `module.json` lists the alignment holes and stitching vias, and these settings:
  - `pin1_chamfer`: size of the corner cut of pad 1.
  - `paste`: the two solder paste windows of each pad, as the `inset` from the pad edge, the `gap` between them (start and end from the pad centre; `pin1_gap` for pad 1) and the corner ratio `rratio`.
  - `antenna_keepout`: `[{"pad": number, "label": [x, y]}]` adds the rule areas described below around those pads, with their label at the given position.
- `footprint.socket`: `{"upstream": "<assets.lock entry>"}` copies a fetched connector footprint unchanged, for a connector module (see below).
- `reuse.pads`: `{"module": "<other module>"}` draws the footprint from another module's pad data.
- `reuse.footprint`: `{"upstream": "<assets.lock entry>", "body": [width, height]}` copies a fetched `.kicad_mod` and replaces its name, description, tags, Value text, model path and ids. Rectangular pads become rounded rectangles (KLC F6.3). The footprint needs a make dependency on the fetched file, which `fetch-rule` provides. Two options apply:
  - `"redraw_outline": true` replaces the silkscreen, fab outline and courtyard, for upstream graphics that break KLC.
  - `"antenna_keepout": [pad numbers]` adds rule areas around those pads: no copper pour on top, no tracks or vias below.

`reuse.model` takes the 3D model from `{"upstream": "<assets.lock entry>"}` or `{"module": "<other module>"}`.

### Connector modules

Set `footprint.kind` to `connector` for a module that mounts on a board-to-board connector. `footprint.socket` names the connector's own footprint, whose pads, graphics and origin are kept, and `module.json` gives the envelope, mounting holes and height zones in that footprint's coordinates. `model.origin` moves the parts of the 3D model, which are drawn about the connector body, to the footprint's origin.

- `footprint.hole_pad` plates the mounting holes with a pad of the given size, numbered as the given pin, a number or a name such as `SH`. A variant's standoff pads get the same number.
- `symbol.shield` adds the pin for a named hole pad: `{"pin", "name", "bottom_x"}`.
- `footprint.variants` adds footprints named `<module>_<variant>`. A variant with `upstream` copies the pads of a fetched footprint to each hole, and its `expect` overrides the module's counts. Each variant needs rules in `module.mk` that add it to `FOOTPRINTS` and `STEPS`.

### Parametric models

With `model.kind` set to `parametric`, `tools/model.py parametric [--variant]` builds the STEP from `model.parts`: boxes, cylinders and pan head screws as `add` and `cut` shapes with a color, and y as in the footprint. A part with `step` places a fetched STEP instead, turned `rotate_x` degrees about X and moved to `at`. `model.default_parts` apply only to the footprint without a variant, and `model.variants` to the named variant.

`model.labels` adds label plates with artwork, each built from the SVG given with `--label <name>=<file>`. An entry has the height `z` of the artwork and a `plate` with its `z` range, corner radius `corner_r` and either `x` and `y` ranges or an `outline` polygon. The SVG's y axis maps to the model's X and its x axis to the model's Y, which reads correctly from above; `"svg_matrix": [0, 1, 1, 0, 0, 0]` swaps them for a label on the underside.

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
