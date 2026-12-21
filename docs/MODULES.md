# Modules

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
6. Add the module to the [README](../README.md): the summary table, a section with the image table, and any new sources under Attribution and license.

## Derived modules

A module that differs from another one only in its texts sets `"extends": "<other module>"` and lists just the values that differ; nested objects are merged. Its symbol is derived from the other module's symbol, and its footprints are drawn from the same data under its own name. It also takes the other module's `model` section, and the files that section names are read from the other module's directory; its `module.mk` builds the models with labels from its own `label.py`, which can import the other module's layout code, as the 9603 does. `"model": null` marks a module without 3D models: the footprints still name them, as KLC F9.3 asks, but nothing is built, checked or rendered. Its `module.mk` then takes its files out of `STEPS` and `RENDERS`.

## Footprint source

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

## Connector modules

Set `footprint.kind` to `connector` for a module that mounts on a board-to-board connector. `footprint.socket` names the connector's own footprint, whose pads, graphics and origin are kept, and `module.json` gives the envelope, mounting holes and height zones in that footprint's coordinates. `model.origin` moves the parts of the 3D model, which are drawn about the connector body, to the footprint's origin.

- `footprint.hole_pad` plates the mounting holes with a pad of the given size, numbered as the given pin, a number or a name such as `SH`. A variant's standoff pads get the same number.
- `symbol.shield` adds the pin for a named hole pad: `{"pin", "name", "bottom_x"}`.
- `footprint.variants` adds footprints named `<module>_<variant>`. A variant with `upstream` copies the pads of a fetched footprint to each hole, and its `expect` overrides the module's counts. Each variant needs rules in `module.mk` that add it to `FOOTPRINTS` and `STEPS`.

## Parametric models

With `model.kind` set to `parametric`, `tools/model.py parametric [--variant]` builds the STEP from `model.parts`: boxes, cylinders and pan head screws as `add` and `cut` shapes with a color, and y as in the footprint. A part with `step` places a fetched STEP instead, turned `rotate_x` degrees about X and moved to `at`. `model.default_parts` apply only to the footprint without a variant, and `model.variants` to the named variant.

`model.labels` adds label plates with artwork, each built from the SVG given with `--label <name>=<file>`. An entry has the height `z` of the artwork and a `plate` with its `z` range, corner radius `corner_r` and either `x` and `y` ranges or an `outline` polygon. The SVG's y axis maps to the model's X and its x axis to the model's Y, which reads correctly from above; `"svg_matrix": [0, 1, 1, 0, 0, 0]` swaps them for a label on the underside.
