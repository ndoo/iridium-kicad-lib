# KiCad Library Convention compliance

The symbols and footprints follow the [KiCad Library Convention](https://klc.kicad.org/) (KLC), as far as a library installed beside KiCad's own can. This page lists where the library departs from it and why, and the points that a reader of the KLC may ask about.

CI runs KiCad's checker, [kicad-library-tools](https://gitlab.com/kicad/libraries/kicad-library-tools), on every pull request through `make klc`. The checker covers part of the KLC, so the library was also read against the full text of the rules (KLC revision of 2026-10-04).

## Accepted checker errors

`tools/klc_check.py` accepts these errors from `klc-exceptions.json`. Any other error fails the check, and so does an entry here that no error needs any more.

<!-- exceptions:begin -->
| Rule | Footprints | Checker message | Reason |
| --- | --- | --- | --- |
| F6.2 | `Iridium_9603*` | Footprint anchor does not match calculated center of Pads or F.Fab | The origin is the center of the socket, which a placement file has to report. The mounting holes and the module envelope on F.Fab are centered elsewhere. |
| F7.4 | `Iridium_9704` | Some THT pads have incorrect layer settings | The 20 ground vias lie under the module and are tented, so they have no mask openings. |
| F9.3 | `*` | 3D model directory is different from footprint directory (found '${RF_MODULE_IRIDIUM_3DMODEL_DIR}/RF_Module_Iridium.3dshapes', should be 'RF_Module_Iridium.3dshapes') | KICAD10_3DMODEL_DIR points at KiCad's own models, so a library installed beside them needs its own path variable. |
| F9.3 | `*` | 3D model is hidden | Each footprint lists two models and KiCad draws every visible one, so the second is hidden. |
<!-- exceptions:end -->

## Symbol exceptions

The 9604 symbol carries two `KLC_S4.2` properties, the form KiCad's own libraries use for a rule that the checker applies wrongly. The checker takes a symbol with supply inputs and supply outputs for a power converter and asks for the inputs on the left and the outputs on the right. The 9604 is a transceiver whose `V_INT` and `VSIM` pins are outputs of internal regulators, so `VCC` stays at the top and `V_INT` stays with the power control pins.

## Notes by rule

| Rule | Note |
| --- | --- |
| G1.11 | The labels on the 3D models are drawn with fonts. The models without the `_Nonfree` suffix use openly licensed fonts only. |
| S4.5, S4.6 | Unconnected pins are kept in the symbols as hidden pins of type "no connect", so every symbol has as many pins as its footprint has pads and the footprint filters need no pad count. |
| S5.2 | The 9603 filter `Iridium?9603*` also matches the 9603N footprints. Both modules use the same land pattern. |
| F4.3, F4.4 | The 20 vias of the 9704 footprint are ground-return vias beside the RF pads and in the central ground pads. They share the number of the pad they lie in, carry the "mechanical" pad property that F6.3 asks of through-hole pads in an SMD footprint, and connect to zones without thermal relief. F4.4 applies to thermal vias, whose pattern comes from the datasheet; Iridium's user guide names the ground pads as the heat path and gives no via pattern, so the library has no `_ThermalVias` variant. |
| F4.5 | The rule areas around the antenna pads are named "Antenna Keepout", in the zone and on `Cmts.User`. |
| F4.6 | The pads of the 9603N socket have a local solder paste margin of -0.015 mm. |
| F5.1 | The silkscreen of the 9603N socket lies under the module once it is mated. It is visible after the socket is soldered, which is when the orientation matters. |
| F6.3 | Footprints derived from a KiCad footprint get rounded rectangle pads in place of rectangular ones, with a corner radius of 25 % of the shorter side and at most 0.25 mm. The 9704 solder paste windows follow Iridium's Launch Pad design (F4.1). |
| F9.3 | The model paths start with `${RF_MODULE_IRIDIUM_3DMODEL_DIR}`, or with the package directory when installed through the Plugin and Content Manager. |

## Planned

These changes alter footprints that may already be placed on a board, so they wait for the next major release:

- One 3D model per footprint, in separate packages with and without third-party content, which removes the "3D model is hidden" exception.
- The 9603N socket taken unchanged from KiCad's `Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket`, with its origin, courtyard (F5.3) and fabrication outline (F5.2).
- The 9603N mounting pads numbered as special pads (S3.7) instead of as ground pin 3.
