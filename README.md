# Iridium Modules KiCad library

Generators for a KiCad symbol, footprint and 3D model library of Iridium satellite transceiver modules. Each module has a symbol, a footprint and a 3D model in one shared library, `Iridium_Modules`.

| Module | Description | Package | Section |
| --- | --- | --- | --- |
| `Iridium_9603` | Iridium 9603 and 9603N short burst data transceiver | 2x10 Samtec SS4 socket, 29.6 x 31.5 mm module | [Iridium 9603](#iridium-9603) |
| `Iridium_9604` | Iridium 9604 hybrid LTE-M, Iridium SBD and GNSS module | 96-pad LGA, 16.0 x 26.0 mm | [Iridium 9604](#iridium-9604) |
| `Iridium_9704` | Iridium Certus 9704 L-band transceiver | 88-pad LGA, 31.5 x 42.0 mm | [Iridium 9704](#iridium-9704) |

This repository contains only original source: the generators, the module definitions and pad data, the build system and CI. It contains no built files and no third-party material. Everything built goes to `out/`, and third-party inputs are downloaded to `third_party/` at build time; both are gitignored. The GitHub Actions workflow builds the library and attaches the zip to a GitHub Release for `v*` tags.

## Using the library in KiCad

Unzip the release zip, then:

1. Preferences > Manage Symbol Libraries: add `Iridium_Modules.kicad_sym`, nickname `Iridium_Modules`.
2. Preferences > Manage Footprint Libraries: add `Iridium_Modules.pretty`, nickname `Iridium_Modules`.
3. Preferences > Configure Paths: set `IRIDIUM_MODULES_3DMODEL_DIR` to the unzipped root. Each footprint loads `${IRIDIUM_MODULES_3DMODEL_DIR}/Iridium_Modules.3dshapes/<footprint name>.step`. The 9604 and 9704 also have a second model, [`Iridium_9604_Free.step`](#iridium-9604) and [`Iridium_9704_Free.step`](#iridium-9704), made without proprietary fonts, logos or vendor CAD.

Symbols are named after their footprints, for example `Iridium_Modules:Iridium_9704`.

### Migrating from the Iridium_9704 library

Earlier releases shipped a library named `Iridium_9704`. To move a design to this one:

- Remove the `Iridium_9704` symbol and footprint library entries and add the `Iridium_Modules` ones.
- Replace the `IRIDIUM_9704_3DMODEL_DIR` path variable with `IRIDIUM_MODULES_3DMODEL_DIR`.
- The footprint reference changes from `Iridium_9704:Iridium_9704` to `Iridium_Modules:Iridium_9704`. Pad names, numbers and geometry are unchanged. Update the footprint field of placed symbols and re-link the footprints on the board.

## Repository layout

| Path | Contents |
| --- | --- |
| `modules/<name>/` | One directory per module: `module.json` (names, descriptions, symbol pin table and layout, footprint parameters, expected counts, 3D model parameters, optional `reuse`), `pads.json` (pad geometry, unless reused or derived), `module.mk` (3D model build rules and fetch rules), and any module-specific code such as a label generator |
| `tools/` | Module-independent code: footprint and symbol generator, 3D model steps, renderer, checks, fetcher |
| `package/` | Licence files for the release zip: its `REUSE.toml` and the notice on third-party content |
| `REUSE.toml`, `LICENSES/` | Licence of the files in this repository, in [REUSE](https://reuse.software/) form |
| `assets.lock` | Third-party inputs |
| `third_party/` | Fetched inputs (`fonts/`, `logos/`, `vendor/`, `kicad/`, `licenses/`); gitignored |
| `out/` | Built files; gitignored |

Everything under `third_party/` is fetched and everything under `out/` is built, so what ships in git is original source only. No directory named `assets/` exists in git; any future original artwork would go in a committed `assets/` directory, never in `third_party/` or `out/`.

## Build

Python 3.13 and GNU make are required. For the 3D models, `7z` (p7zip) or `cabextract` is also needed to unpack the Times New Roman and Arial exes.

```
pip install -r requirements.txt
make
```

`make` builds every module under `modules/`; `make MODULES=9704` builds only the named ones (the symbol library then holds only those). `make footprint symbol` needs no downloads for a module with its own pad data; a module that reuses an upstream footprint (the 9604) fetches that one file first. `make fetch` downloads all the inputs; `make step` and `make package` fetch them as needed. `make render` draws each module's footprint, symbol and 3D model with `kicad-cli pcb render`, the same approach as the kicad-render-pcb GitHub Action but on KiCad 10. It needs `kicad-cli` and `rsvg-convert`; `KICAD_CLI` selects the command, and `tools/kicad-cli-docker.sh` runs it from the official KiCad Docker image, as CI does. Other targets: `label`, `can`, `check`, `klc`, `clean` (removes `out/`), `distclean` (also removes `third_party/`). Variables `PYTHON`, `OUT` and `THIRD_PARTY` can be overridden.

Output layout:

| Path | Contents |
| --- | --- |
| `out/Iridium_Modules.kicad_sym` | Symbol library, one symbol per module |
| `out/Iridium_Modules.pretty/<name>.kicad_mod` | Footprint, one file per module and footprint variant |
| `out/Iridium_Modules.3dshapes/<name>.step` | 3D model, one file per footprint, plus `Iridium_9604_Free.step` and `Iridium_9704_Free.step` |
| `out/build/<module>/` | Intermediates for a module's 3D model |
| `out/Iridium_Modules-kicad-lib.zip` | `make package`: the three libraries, `INSTALL.txt`, `REUSE.toml` and `LICENSES/` |
| `out/render/<module>/` | `make render`: `render-top.png`, `render-bottom.png`, `render-angled.png`, `render-rotating.gif`, `render-footprint.png`, `render-symbol.png` |

Footprint UUIDs are derived from fixed keys, so rebuilds of footprints and symbols are byte-identical.

## Adding a module

1. Create `modules/<name>/` and add `module.json` and, unless the pads are reused, `pads.json`, following `modules/9704/`. The module's name in `module.json` must be `Iridium_<name>`; it becomes the symbol name and the footprint and STEP file name. Give it its own `uuid_namespace`.
2. In `module.json`, list the pad geometry file, alignment holes, stitching via pads, the expected pad, via and pin counts, and the symbol's power, ground and signal pins and layout. `make check` and the generators fail if the built counts differ from the expected ones. `symbol.margin_rows` sets the room above and below the pin rows (default 4).
3. To reuse instead of copy, add a `reuse` section. `"footprint": {"upstream": "<assets.lock entry>", "body": [width, height]}` derives the footprint from a fetched `.kicad_mod`: its name, description, tags, Value text, 3D model path and ids change, so its pads, graphics and text are the upstream's own, and `body` is its size on the board. `"redraw_outline": true` also replaces its silkscreen, fab outline and courtyard with the generator's own around `body` and turns the fab reference along the longer side, for upstream graphics that break KLC. `"antenna_keepout": [pad numbers]` then adds rule areas around each of those pads: no copper pour on top, no tracks or vias below. `"pads": {"module": "<other module>"}` draws the footprint from another module's pad data. `"model": {"upstream": "<assets.lock entry>"}` or `{"module": "<other module>"}` takes the 3D model. A module has exactly one of `footprint.pads`, `reuse.pads` and `reuse.footprint`.
4. For a 3D model, add a `model` section and a `modules/<name>/module.mk` that adds any intermediate targets to `LABELS` and `CANS` and defines the rule for `$(OUT)/$(LIB).3dshapes/Iridium_<name>.step`. A model that no footprint loads, such as `Iridium_9604_Free.step`, is added to `EXTRA_STEPS`, and a section appended to `INSTALL_NOTES` describes it in `INSTALL.txt`. `modules/9704/module.mk` shows a model built from a vendor STEP and a generated label (kind `vendor-step+label`); `modules/9604/module.mk` shows a reused upstream STEP with an edited part and a generated label (kind `step-edit`). Label generators share the path, glyph, text-line and logo helpers in `tools/labellib.py`. A module with a fetched footprint also adds the fetch rule and makes its footprint depend on the fetched file.
5. A module that mounts on a board-to-board connector sets `footprint.kind` to `connector` (see `modules/9603/`). Its `pads.json` lists pads in KiCad footprint coordinates, with the origin on the connector, and `module.json` gives the connector body, the envelope, the mounting holes and the height zones. `footprint.variants` adds footprints named `<module>_<variant>`: a variant with `upstream` copies the pads of a fetched KiCad footprint to each hole, and the footprint without a variant drills the holes; `footprint.hole_pad` plates them, with a pad of the given size numbered as the given pin, and gives a variant's standoff solder rings the same number. A variant's `expect` overrides the module's counts. The footprint of each variant needs a rule in `module.mk` that adds it to `FOOTPRINTS`, and a model of the same name in `STEPS`.
6. A `model.kind` of `parametric` builds the STEP from boxes and cylinders listed in `model.parts` (`add` and `cut` shapes, a colour, and y as in the footprint). A part with `step` (an `assets.lock` entry) places a fetched STEP, turned `rotate_x` degrees about X and moved to `at`, keeping its colours. `model.default_parts` are added to the model of the footprint without a variant, `model.variants` adds parts to the model of one variant, and `tools/model.py parametric [--variant]` writes it.
7. Add the module to the table above and give it a section below, using the same subheadings as the existing ones.
8. Add any third-party inputs to `assets.lock`, and give the licence of the module's built files in `package/REUSE.toml`.

## Testing and CI

There are no unit tests. Changes are checked by the GitHub Actions workflow, which runs on every pull request and on pushes to `main`:

- `build` runs `make package`, `make check CHECK_STEP=1` (pad and pin counts against each `module.json`, non-empty STEP) and `make render`, and uploads the library zip and the renders.
- `klc` runs the KiCad Library Convention checks on the footprints and symbols with `make klc`.
- `pages` publishes the renders to GitHub Pages on pushes to `main`.
- `release` attaches the zip and renders to a GitHub Release for `v*` tags.

See [CONTRIBUTING.md](CONTRIBUTING.md) for running the same checks locally.

## Third-party inputs

`tools/fetch.py` downloads the inputs listed in `assets.lock`, checking each download and each extracted file against its sha256, trying the listed mirrors in order.

| Entry | Used by | Source | Licence note |
| --- | --- | --- | --- |
| `vendor-step` | 9704 | Ground Control RockBLOCK 9704 STEP zip | Vendor CAD; used to derive the shield can geometry |
| `iridium-logo` | 9704, 9604 | Wikimedia Commons | Trademark of Iridium Satellite LLC |
| `ce-logo` | 9704 | Wikimedia Commons | CE marking; URL is not revision-pinned, the checksum is the pin |
| `myriadpro-*` | 9704 | Public GitHub repo pinned to a commit, plus jsDelivr and githack copies of it (Regular also from a second repo) | Adobe commercial font; fetched, never committed or re-hosted |
| `timesbd` | 9704 | `times32.exe` from the SourceForge corefonts project, plus raw GitHub and CDN copies of the same file | Microsoft core fonts EULA: redistribution of the unmodified original only |
| `times`, `arialbd` | 9604 | `times32.exe` and `arial32.exe` from the SourceForge corefonts project, plus raw GitHub and CDN copies of the fonts | Same EULA |
| `tex-gyre-heros-bold`, `tex-gyre-termes` | 9604 free label | TeX Gyre 2.004 zips from GUST, plus archive.org copies of them | GUST Font License (LPPL 1.3c or later) |
| `source-sans-3-*` | 9704 free label | Adobe's `source-sans` repo pinned to a commit, plus a jsDelivr copy of it | SIL Open Font License 1.1 |
| `figtree` | 9604 and 9704 free labels | Google Fonts repo pinned to a commit, plus a jsDelivr copy of it | SIL Open Font License 1.1 |
| `kicad-ublox-sara-footprint` | 9604 | KiCad `kicad-footprints`, `RF_GSM.pretty/ublox_SARA_LGA-96.kicad_mod`, GitLab raw at commit `18227ee1` | CC-BY-SA 4.0 with the KiCad library exception; fetched, never committed; the 9604 footprint is derived from it |
| `kicad-ublox-sara-step` | 9604 | KiCad `kicad-packages3D`, `RF_GSM.3dshapes/ublox_SARA_LGA-96.step`, GitLab raw at commit `8490a156` | Same licence; the 9604 model changes the height of its shield |
| `kicad-ufl-step` | 9603 | KiCad `kicad-packages3D`, `Connector_Coaxial.3dshapes/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step`, GitLab raw at commit `a0244fe3` | CC-BY-SA 4.0 with the KiCad library exception; fetched, never committed; placed in the 9603 models |
| `kicad-wuerth-wa-smsi-m2-h6-footprint` | 9603 | KiCad `kicad-footprints`, `Mounting_Wuerth.pretty/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod`, GitLab raw at commit `3d2b27e6` | CC-BY-SA 4.0 with the KiCad library exception; fetched, never committed; the pads of the `Iridium_9603_WA-SMSI-M2` footprint are copied from it |
| `license-*` | release zip | SPDX licence list pinned to a commit, plus jsDelivr copies of it | Licence texts, copied into the zip's `LICENSES/` |

The release zip contains content derived from these inputs; responsibility for distributing it rests with whoever publishes it. `FETCH_UA` sets the download User-Agent, and `FETCH_MIRROR_FIRST=<substring>` tries a matching mirror first. Every mirror must serve bytes matching its recorded sha256; `make verify` checks the fetched files and `python tools/fetch.py --check-mirrors` downloads and checks every mirror.

## Iridium 9603

The Iridium 9603 and 9603N short burst data transceiver: 31.5 x 29.6 x 8.1 mm, mated to a 2x10, 0.4 mm Samtec board-to-board socket, with a U.FL RF connector and two mounting holes. One symbol and footprint set covers both variants. Developers guide, revision 3.1: <https://cdn.rock7.com/docs/9603-Developers-guide.pdf>. Definition: `modules/9603/`.

<table>
  <tr>
    <td colspan="6" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-angled.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-angled.png" alt="Angled view of the 3D model" width="800"></a></td>
  </tr>
  <tr>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-top.png" alt="Top view of the 3D model" width="280"></a><br><sub>Top</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-bottom.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-bottom.png" alt="Bottom view of the 3D model" width="280"></a><br><sub>Bottom</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-rotating.gif" alt="Rotating view of the 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-footprint.png" alt="Footprint" width="400"></a><br><sub><b>Footprint</b></sub></td>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603/render-symbol.png" alt="Symbol" width="400"></a><br><sub><b>Symbol</b></sub></td>
  </tr>
</table>

The images are built from `main` by the workflow and published to GitHub Pages, so they are not committed.

### Footprint

The footprint is the host side of the module: the land pattern of the Samtec SS4-10-3.50-L-D-K-TR socket and the two mounting holes. Its origin is the centre of the socket body, so a position file reports where the socket is placed; the module is mated by hand. The guide's text names the -3.00 socket, but its drawings show 6.0 mm board to board, which is the -3.50 part. The pads follow [Samtec's recommended layout](https://suddendocs.samtec.com/prints/ss4-xx-x.xx-x-d-x-xx-tr-footprint.pdf) (revision K). The module envelope, height limits and standoff positions, (-14.80, -25.59) mm and (10.20, -25.59) mm, follow the guide's figures 2 to 4 and are drawn on `Dwgs.User`; the envelope is also on `F.Fab`. The 0.17 mm gap between pads is below KiCad's default 0.2 mm clearance, so set the board's minimum clearance to 0.17 mm or less.

| Footprint | Mounting hardware |
| --- | --- |
| `Iridium_9603` | Two plated 3.73 mm holes with 5.25 mm pads, for the guide's McMaster-Carr hardware, listed on `Dwgs.User`: 95117A411 press-in nut, 94669A100 spacer and 90272A080 screw. The pads are numbered as ground pin 3 and have no paste, so the spacer and nut seat on bare copper and bond the module case to the host ground plane, as the guide asks |
| `Iridium_9603_WA-SMSI-M2` | Wuerth WA-SMSI-M2 H6mm 9774060243 SMT standoff pads at each hole, copied from the KiCad footprint. The solder rings are numbered as ground pin 3, so the standoffs, soldered with the socket and taking M2 screws, bond the module case to GND |

### Symbol

Names, numbers and directions are from table 7 of the guide. The ground and `EXT_PWR` pins are native pin stacks, and the reserved pins 16 and 17 are hidden no-connect pins.

### 3D model

The model is generated from `modules/9603/module.json`: the module board and shields, the socket and plug at the 6.0 mm board-to-board height with their pin tails, the KiCad `U.FL_Hirose_U.FL-R-SMT-1_Vertical` model, and the hardware of each footprint. The board and shields are `modules/9603/base.step`, geometry drawn for this library and moved into the footprint's frame (turned 180 degrees about Z, board underside at 6.0 mm) by `tools/model.py register`. The socket and plug are boxes whose dimensions were measured from Samtec's SS4-10-3.50-L-D-K-FR and ST4-10-2.50-L-D-P-TR 3D models, which this repository does not include, and the gold pin tails are boxes on the pad positions. The ST4-10-2.50 is the plug the guide names for the module, and with the SS4-3.50 it gives the 6.0 mm board-to-board height in Samtec's stack height table. McMaster-Carr's terms do not allow redistributing its CAD, so the nut, spacer and screw are drawn from the dimensions it lists. The build rules are in `modules/9603/module.mk`.

## Iridium 9604

The Iridium 9604 hybrid LTE-M, Iridium SBD and GNSS module: 96-pad LGA in the u-blox SARA form factor, 16.0 x 26.0 x 2.4 mm. Data sheet (a preliminary fact sheet without a pin table): <https://www.groundcontrol.com/wp-content/uploads/2026/07/Iridium-9604-Data-Sheet.pdf>. Definition: `modules/9604/`.

<table>
  <tr>
    <td colspan="6" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-angled.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-angled.png" alt="Angled view of the 3D model" width="800"></a></td>
  </tr>
  <tr>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-top.png" alt="Top view of the 3D model" width="280"></a><br><sub>Top</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-bottom.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-bottom.png" alt="Bottom view of the 3D model" width="280"></a><br><sub>Bottom</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-rotating.gif" alt="Rotating view of the 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-footprint.png" alt="Footprint" width="400"></a><br><sub><b>Footprint</b></sub></td>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-symbol.png" alt="Symbol" width="400"></a><br><sub><b>Symbol</b></sub></td>
  </tr>
</table>

The images are built from `main` by the workflow and published to GitHub Pages. They show the label artwork, so they are not committed.

### Footprint

The footprint is derived from the KiCad `ublox_SARA_LGA-96` footprint (`reuse.footprint` in `modules/9604/module.json`; the file is fetched at a pinned commit). `tools/kicad.py` copies it and changes the footprint name, the description, the tags, the Value text, the 3D model path, the ids, the silkscreen, the fab outline and the courtyard, so the 96 pads, the 96 separate paste apertures and the text are the KiCad footprint's own. The KiCad silkscreen cuts the pin-1 corner with a diagonal that lies under the module, so these graphics are redrawn (`redraw_outline`):

- the silkscreen is a rectangle 0.11 mm outside the body, with a 0.48 x 0.33 mm triangle beside it, level with pin 1 and pointing at it; the triangle's tip is on the outline, and the line stops one line width (0.12 mm) short of it on both sides;
- the courtyard is 0.25 mm outside the body, stepped out to 0.52 mm around the triangle;
- the fab outline has a 1 mm pin-1 bevel, and the fab reference runs along the longer side.

`antenna_keepout` adds rule areas around pads 31 (`ANT_GNSS_SAT`) and 56 (`ANT`), reaching 0.3 mm to the neighbouring pads, 0.4 mm towards the middle of the module and 0.25 mm towards its edge. On the module's own layer they keep copper pours out, and leave tracks free for the RF line. On every layer below they block tracks and vias, so that no digital line runs under an RF connection; a rule area cannot tell one net from another, so ground tracks and vias are blocked too, while ground planes are allowed. KiCad 10.0.1 was found not to report tracks or vias inside a rule area in DRC. The RF line beyond the pads is for the board design to keep clear. The figures follow section 2.4.1.1 of u-blox's [SARA-R5 system integration manual](https://docs.sparkfun.com/SparkFun_MicroMod_LTE_GNSS_Function_Board_u-blox_SARA-R5/assets/component_documentation/SARA-R5_SysIntegrManual_UBX-19041356.pdf), since the Iridium fact sheet gives none. The manual also asks for a void on the layer below when that layer is closer than 0.2 mm, which depends on the board stack-up and is left to the board. There are no vias or alignment holes.

### Symbol

All 96 pins come from the module symbol in Iridium's open-source 9604 Launch Pad design ([schematic](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html) IRDM-5220-SCH-001, CC BY-SA 4.0), because the public fact sheet has no pin table: names, numbers and electrical types are typed into `modules/9604/module.json`. `GND` (51 pins) and `VCC` (pins 51 to 53) are native KiCad pin stacks, so the symbol file has 44 pin entries for 96 pins. `V_BKCP_GNSS` is spelled as in the source. The fact sheet gives a satellite transmit current of up to 4.5 A, and the reference design has three `VCC` pins; confirm the supply pins with Iridium, and replace this table if an official one is published.

### 3D model

The model is the KiCad `ublox_SARA_LGA-96` STEP, fetched at a pinned commit (`reuse.model`), with the straight wall of its shield stretched by 0.2 mm so the body is 2.4 mm high as in the fact sheet. The radiused top edge is moved up without scaling, so its radii are unchanged.

On top of the shield is a label plate and its artwork, built by `modules/9604/label.py` after Iridium's [label mockup](https://ifp.iridium.com/wp-content/uploads/2026/05/Iridium-9604-label-mockup-module-top-bottom_0.png) as flat faces 0.015 mm above the shield. The text is Arial Bold at its own character widths with each line tracked to the mockup, `e4` is Times New Roman, and the logo is the fetched SVG. The serial numbers are the mockup's placeholders. The Data Matrix is rebuilt from the data codewords of the mockup's symbol, which decodes to a u-blox SARA-S520 label string rather than to the values printed beside it.

`Iridium_9604_Free.step` is the same model with a label that uses no proprietary font or logo (`label.py --free`). The text is TeX Gyre Heros Bold, `e4` is TeX Gyre Termes, the logo is reduced to the word "iridium" set in Figtree, without the dots and the registered mark, and an empty frame takes the place of the Data Matrix. The body is still the KiCad STEP under CC-BY-SA 4.0 with the KiCad library exception, and "Iridium" remains a trademark of Iridium Satellite LLC. To use it, open the properties of the placed footprint and change the file name on the 3D Models tab to `${IRIDIUM_MODULES_3DMODEL_DIR}/Iridium_Modules.3dshapes/Iridium_9604_Free.step`.

`tools/model.py step-edit` adds the label and stretches the shield, and the build rules are in `modules/9604/module.mk`.

## Iridium 9704

The Iridium Certus 9704 L-band transceiver module: 88-pad LGA, 31.5 x 42.0 mm. Datasheet and product page: <https://www.iridium.com/products/iridium-certus-9704/>. Definition: `modules/9704/`.

<table>
  <tr>
    <td colspan="6" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-angled.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-angled.png" alt="Angled view of the 3D model" width="800"></a></td>
  </tr>
  <tr>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-top.png" alt="Top view of the 3D model" width="280"></a><br><sub>Top</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-bottom.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-bottom.png" alt="Bottom view of the 3D model" width="280"></a><br><sub>Bottom</sub></td>
    <td colspan="2" width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-rotating.gif" alt="Rotating view of the 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-footprint.png" alt="Footprint" width="400"></a><br><sub><b>Footprint</b></sub></td>
    <td colspan="3" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-symbol.png" alt="Symbol" width="400"></a><br><sub><b>Symbol</b></sub></td>
  </tr>
</table>

The images are built from `main` by the workflow and published to GitHub Pages. They show the label artwork, so they are not committed.

### Footprint

88 SMD pads from `modules/9704/pads.json`, ground stitching vias on ten ground pads (20 vias), and the module's two alignment holes drawn on `Dwgs.User`. The footprint is turned a quarter turn from the pad data's orientation, which puts pin 1 on the top edge next to the right corner.

Pin 1 is the corner pad, so the silkscreen triangle is on that corner of the outline, and the lines stop one line width (0.12 mm) short of it. The courtyard is 0.25 mm outside the body, stepped out to 0.51 mm around the triangle.

### Symbol

Signal pins are listed in `modules/9704/module.json`. Ground, `V_BAT_MAIN` and `V_BAT_PA` are native KiCad pin stacks, and the 30 unconnected pins are hidden inside the body, so the symbol file has 52 pin entries for 88 pins.

### 3D model

The model is built from three parts:

- `modules/9704/label.py` builds the label artwork as SVG from the fetched fonts and logos.
- `tools/model.py can` extracts the shield can geometry from the vendor STEP.
- `tools/model.py assemble` combines a PCB box, the can and the label into the module STEP.

`Iridium_9704_Free.step` is the same module without third-party artwork or vendor geometry. Its label (`label.py --free`) is set in Source Sans 3, the logo is reduced to the word "iridium" set in Figtree, and the places of the CE mark and the GMPCS-MoU seal are blank. Its shield (`tools/model.py plain-can`) is a plain block of the same size as the real one with rounded edges, built the way KiCad draws the shield of its SARA model, without the flared rim and the hollow inside. The file is under the MIT licence, and "Iridium" remains a trademark of Iridium Satellite LLC. To use it, open the properties of the placed footprint and change the file name on the 3D Models tab to `${IRIDIUM_MODULES_3DMODEL_DIR}/Iridium_Modules.3dshapes/Iridium_9704_Free.step`.

The build rules are in `modules/9704/module.mk`.

## License

The source in this repository is released under the [MIT License](LICENSE). The built release zip also contains content derived from the third-party inputs above, which the MIT License does not cover; the `REUSE.toml` in the zip gives the licence of each file.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Coding agents should also read [AGENTS.md](AGENTS.md).
