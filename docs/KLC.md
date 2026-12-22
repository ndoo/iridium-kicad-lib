# KiCad Library Convention compliance

The symbols and footprints follow the [KiCad Library Convention](https://klc.kicad.org/) (KLC), as far as a library installed beside KiCad's own can. This page lists where the library departs from it and why, and the points that a reader of the KLC may ask about.

CI runs KiCad's checker, [kicad-library-tools](https://gitlab.com/kicad/libraries/kicad-library-tools), on every pull request through `make klc`. The checker covers part of the KLC, so the library was also read against the full text of the rules (KLC revision of 2026-10-04).

## Accepted checker errors

`tools/klc_check.py` accepts these errors from `klc-exceptions.json`. Any other error fails the check, and so does an entry here that no error needs any more.

<!-- exceptions:begin -->
| Rule | Footprints | Checker message | Reason |
| --- | --- | --- | --- |
| F6.2 | `Iridium_960[23]*` | Footprint anchor does not match calculated center of Pads or F.Fab | The origin is the center of the socket's pads, as in KiCad's socket footprints, which a placement file has to report. The mounting holes and the module envelope on F.Fab are centered elsewhere. |
| F7.4 | `Iridium_9704` | Some THT pads have incorrect layer settings | The 20 ground vias lie under the module and are tented, so they have no mask openings. |
| F9.3 | `*` | 3D model directory is different from footprint directory (found '${RF_MODULE_IRIDIUM_3DMODEL_DIR}/RF_Module_Iridium.3dshapes', should be 'RF_Module_Iridium.3dshapes') | KICAD10_3DMODEL_DIR points at KiCad's own models, so a library installed beside them needs its own path variable. |
<!-- exceptions:end -->

## Symbol exceptions

The 9604 symbol carries two `KLC_S4.2` properties, the form KiCad's own libraries use for a rule that the checker applies wrongly. The checker takes a symbol with supply inputs and supply outputs for a power converter and asks for the inputs on the left and the outputs on the right. The 9604 is a transceiver whose `V_INT` and `VSIM` pins are outputs of internal regulators, so `VCC` stays at the top and `V_INT` stays with the power control pins.

## Notes by rule

| Rule | Note |
| --- | --- |
| G1.11 | The labels on the 3D models are drawn with fonts. The free flavor uses openly licensed fonts only. |
| S4.5, S4.6 | Unconnected pins are kept in the symbols as hidden pins of type "no connect", so every symbol has as many pins as its footprint has pads and the footprint filters need no pad count. |
| S3.7, F2.1 | The mounting pads of the 9602, 9602N, 9603 and 9603N footprints, and the casework pad and the body legs of the MMCX plugs in the 9602 and 9602N footprints, are the shield pad `SH`, and the symbols have the matching pin `SHIELD`. Iridium's developer's guide bonds the module case to the host board's ground through the mounting screws. |
| S5.2 | The 9603 filter `Iridium?9603*` also matches the 9603N footprints, and the 9602 filter `Iridium?9602*` the 9602N footprint. Each pair of modules uses the same land pattern. |
| F4.3, F4.4 | The 20 vias of the 9704 footprint are ground-return vias beside the RF pads and in the central ground pads. They share the number of the pad they lie in, carry the "mechanical" pad property that F6.3 asks of through-hole pads in an SMD footprint, and connect to zones without thermal relief. F4.4 applies to thermal vias, whose pattern comes from the datasheet; Iridium's user guide names the ground pads as the heat path and gives no via pattern, so the library has no `_ThermalVias` variant. |
| F4.5 | The rule areas around the antenna pads are named "Antenna Keepout", in the zone and on `Cmts.User`. |
| F4.2, F5.2, F5.3 | The socket in the 9603 and 9603N footprints is KiCad's `Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket`, copied unchanged with its origin, pads, silkscreen, fabrication outline and courtyard. The generator adds the mounting pads, their courtyards, and the module envelope, RF connector and height zones on `Dwgs.User`. |
| F4.2, F5.2, F5.3 | The 9602 and 9602N footprints copy the pads, silkscreen and fabrication outline of KiCad's `PinSocket_2x10_P1.27mm_Vertical_SMD`, and those of `MMCX_Molex_73415-1471_Vertical` for the two MMCX plugs, whose land pattern is that of the Samtec plug. The casework seats on the board, so the module envelope is the courtyard and the silkscreen outline. |
| F5.1 | The silkscreen of the 9603N socket, and of the socket and the MMCX plugs in the 9602 and 9602N footprints, lies under the module once it is mated. It is visible after the socket is soldered, which is when the orientation matters. The 9602 and 9602N outline on the silkscreen stays visible around the casework. |
| F6.1, F6.3 | The 9602 and 9602N footprints are surface-mount footprints with through-hole pads: the socket is placed by machine, and the pads of the MMCX plugs and the mounting pads carry the "mechanical" pad property that F6.3 asks of through-hole pads in such a footprint. The casework pad has copper and a mask opening and no paste, as the casework is pressed onto it by the screws. |
| F6.3 | Footprints derived from a KiCad footprint get rounded rectangle pads in place of rectangular ones, with a corner radius of 25 % of the shorter side and at most 0.25 mm. The 9704 solder paste windows follow Iridium's Launch Pad design (F4.1). |
| F9.3 | Each footprint lists one model, named after it; the free and nonfree flavors build that file from different inputs. The model paths start with `${RF_MODULE_IRIDIUM_3DMODEL_DIR}`, or with the package directory when installed through the Plugin and Content Manager. |
