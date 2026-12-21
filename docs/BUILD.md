# Build

The build needs Python 3.13, GNU make, and `7z` or `cabextract`.

```
make venv
make
```

`make venv` creates `.venv` with the packages of `requirements.txt` and `requirements-ci.txt`, and later runs of `make` use it. To use another environment, install `requirements.txt` into it and leave `.venv` out. `make help` lists the targets.

| Target | Result |
| --- | --- |
| `make` | Symbols, footprints and 3D models of every module, in `out/free/` |
| `make footprint symbol` | Symbols and footprints only |
| `make pcm` | Plugin and Content Manager package, `out/free/RF_Module_Iridium-free-pcm.zip` |
| `make package` | Zip for manual installation, `out/free/RF_Module_Iridium-free-kicad-lib.zip` |
| `make release` | Both zips of both flavors |
| `make render` | The images in the README, in `out/free/render/`; needs KiCad 10's `kicad-cli` and `rsvg-convert` |
| `make check` | Each `module.json` against its schema, and the pad, via and pin counts against it |
| `make clean`, `make distclean` | Remove `out/`; `distclean` also removes `third_party/` |

The default build is the free flavor, which reads nothing from `nonfree/` and downloads openly licensed inputs only. `FLAVOR=nonfree` with any target builds the nonfree flavor in `out/nonfree/`, from the inputs in `nonfree/assets.lock` as well.

Third-party inputs are downloaded as needed. `MODULES=9704` limits a build to the named modules, and `KICAD_CLI` sets the `kicad-cli` command; `tools/kicad-cli-docker.sh` runs it from the KiCad Docker image.

`cadquery-ocp` must stay on 7.9.x (see `requirements.txt`).

## Fetching inputs

`make fetch` downloads the inputs in `assets.lock`, trying the mirrors in order and checking every file against its sha256. `make verify` checks the fetched files, and `python tools/fetch.py --check-mirrors` checks every mirror. With `FLAVOR=nonfree` the make targets also cover `nonfree/assets.lock`, and `--lock <file>` adds a lock file to `tools/fetch.py`. CI checks the mirrors that a pull request adds or changes, and a monthly workflow checks all of them and reports failures in an issue labelled `dead-mirror`. `FETCH_UA` sets the download User-Agent, and `FETCH_MIRROR_FIRST=<substring>` tries a matching mirror first.

## Repository layout

| Path | Contents |
| --- | --- |
| `modules/<name>/` | Module definition (`module.json`), pad data, 3D model build rules and label generator |
| `tools/` | Shared generators, renderer, checks and fetcher |
| `package/` | License files, install text and metadata for the packages |
| `nonfree/` | [Overlay](../nonfree/README.md) for the nonfree flavor: its inputs, label artwork and package files |
| `library.json` | Library name and the path variable of the 3D models |
| `docs/` | This file, the [module reference](MODULES.md), and [KLC compliance](KLC.md) and its accepted exceptions, which `klc-exceptions.json` lists for the checker |
| `assets.lock` | Third-party inputs of the free flavor, with their sources, checksums and licenses |
| `third_party/` | Fetched inputs; gitignored |
| `out/<flavor>/` | Built library, packages and renders; gitignored |
