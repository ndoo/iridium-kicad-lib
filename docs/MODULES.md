# Modules

## Adding a module

A new module must build with `make` and `make FLAVOR=nonfree`, and pass `make check` and `make klc`, without changes to `tools/`. Use an existing module as the starting point:

| Example | Shows |
| --- | --- |
| `modules/9704/` | LGA with its own pad data; model from a shield can and a label (`can+label`), with another can in the nonfree flavor |
| `modules/9604/` | Footprint and model derived from fetched KiCad files (`step-edit`) |
| `modules/9603N/` | Board-to-board connector with footprint variants; model from basic shapes (`parametric`) |
| `modules/9603/` | Module derived from another one (`extends`) |
| `modules/9602N/` | Connector module that seats on the board, with RF plugs copied from a fetched footprint; nonfree labels read from fetched drawings |

1. Create `modules/<name>/module.json`; `make check` validates it against `tools/module.schema.json`. Its `name` is the part number and must match the directory. It names the symbol, and `Iridium_<name>` names the footprint and its 3D models. Give it its own `uuid_namespace`, the symbol's pins and layout, and the expected pad, via and pin counts. `symbol.margin_rows` sets the room above and below the pin rows (default 4).
2. Choose one source for the footprint, as described below.
3. Add a `model` section and a `module.mk` with the rule for its 3D model. A footprint loads one model, `Iridium_<name>.step`, which both flavors build under that name: the free one from openly licensed inputs only. Add intermediates to `CANS`. The Makefile gives `module.mk` these helpers:
   - `$(call fp,<name>)` and `$(call step,<name>)`: the paths of the footprint and the model named `Iridium_<name>`.
   - `$(eval $(call fetch-rule,<file under third_party>,<assets.lock entry>))`: fetches one input when a rule depends on its file.
   - `$(call label-rules,<module>)`: the rule for `label.svg` from the flavor's `label.py`; a second argument such as `top bottom` builds `label-<side>.svg` for each side instead. Label generators share helpers in `tools/labellib.py`.
4. For the nonfree flavor, add `nonfree/modules/<name>/label.py`, which imports the layout of the module's own `label.py` and sets the printed label's fonts and marks, or reads the artwork from a fetched label drawing with `nonfree/tools/pdf_paths.py`. A `nonfree/modules/<name>/module.mk` is read before the module's `module.mk` and can set variables that it defines with `?=`, as the 9704 does for its can.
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
- `"courtyard": "envelope"` is for a module whose casework seats on the board: the envelope becomes the courtyard and the silkscreen outline, and the socket's own courtyard and texts are left out. `envelope_radius` rounds the corners of the envelope, the courtyard and the silkscreen outline to the casework's corner radius. `height_zones`, `rf_connector` and `hardware_note` are optional. `hardware_note` is a note on Dwgs.User with a leader to each mounting hole; where the holes are not in one row, `hardware_note_y` gives its height on the 1 mm grid.
- `footprint.rf_plug` and `footprint.rf_connectors` add one RF plug per connector at its `center`, with the name at `label`. The plug's `upstream` names a fetched footprint whose pads and graphics are copied: pad 1 becomes the connector's `pin` and the other pads its `shield_pin`, and its through-hole pads get the "mechanical" pad property (KLC F6.3).
- `footprint.contact_pad` adds one pad on `F.Cu` and `F.Mask` where metal casework meets the board: the envelope, drawn in by what keeps it 0.2 mm clear of the silkscreen, less the polygon `opening`, its corners there rounded to 0.25 mm, with the pad number `pin` and its anchor `at` a point inside it.
- `footprint.drawings` adds polygons to `Dwgs.User`; a polygon with `"layer": "F.Fab"` goes on that layer, and with `"closed": false` it is left open, for an outline that ends on the envelope.
- `footprint.expect_pads` gives the position of named pads, which `make check` compares with the built footprint, so a mirrored or turned socket fails. `expect.tht` is the count of through-hole pads.
- `footprint.variants` adds footprints named `<module>_<variant>`. A variant with `upstream` copies the pads of a fetched footprint to each hole, and its `expect` overrides the module's counts. Each variant needs rules in `module.mk` that add it to `FOOTPRINTS` and `STEPS`.

## Parametric models

With `model.kind` set to `parametric`, `tools/model.py parametric [--variant]` builds the STEP from `model.parts`: boxes, cylinders, prisms and pan head screws as `add` and `cut` shapes with a color, and y as in the footprint. A `prism` has the fields of a label plate. A `block` is a box with optional polygon `notches`, its vertical edges rounded to `corner_r` or to the radius that `corners` gives for a place as `[x, y, radius]`, and an optional `chamfer` of the edges of its top or bottom `face` by `size`, and of those along the notches by `notch_size`. A part's `fillet` rounds the sharp edges of its `add` shapes to `radius` before the `cut` shapes are taken out, and leaves the edges at the heights in `except_z` sharp. `pad_boxes` puts a box on each socket pad, and takes `"along": "y"` for a socket whose rows run along y. A part with `step` places a fetched STEP instead, turned `rotate_x` degrees about X and moved to `at`. `model.default_parts` apply only to the footprint without a variant, and `model.variants` to the named variant.

`model.labels` adds label plates with artwork, each built from the SVG given with `--label <name>=<file>`. An entry has the height `z` of the artwork and a `plate` with its `z` range, corner radius `corner_r` and either `x` and `y` ranges or an `outline` polygon. The SVG's y axis maps to the model's X and its x axis to the model's Y, which reads correctly from above; `"svg_matrix": [0, 1, 1, 0, 0, 0]` swaps them for a label on the underside. `svg_to_step_offset` moves the artwork, for an SVG whose origin is a corner of its label. `"facing": "down"` turns the artwork faces to the underside.

`model.engravings` names recesses that a build can cut into a part: `--engrave <name>=<file>` cuts the filled paths of that SVG out of the entry's `part` from the first height of `z` up, placed with `svg_matrix` and `svg_to_step_offset` as a label. A build that leaves the option out leaves the part whole. The 9602N builds its SVG with `modules/9602N/engraving.py`, and the nonfree flavor with the script of the same name under `nonfree/modules/9602N/`.
