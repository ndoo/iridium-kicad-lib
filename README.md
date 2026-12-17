# Iridium modules KiCad library

KiCad symbols, footprints and 3D models for Iridium satellite transceiver modules, in one shared library named `RF_Module_Iridium`. [Install it](#installation) with KiCad's Plugin and Content Manager or from a release zip; this repository holds the source that generates it.

| Symbol | Module | Package |
| --- | --- | --- |
| [`9603N`](#iridium-9603n) | Iridium 9603N SBD transceiver | 2x10 board-to-board socket, 29.6 x 31.5 mm module |
| [`9603`](#iridium-9603n) | Iridium 9603 SBD transceiver, discontinued | As the 9603N |
| [`9604`](#iridium-9604) | Iridium 9604 hybrid LTE-M, Iridium SBD and GNSS module | 96-pad LGA, 16.0 x 26.0 mm |
| [`9704`](#iridium-9704) | Iridium Certus 9704 L-band transceiver | 88-pad LGA, 31.5 x 42.0 mm |

## Installation

The library needs KiCad 10 or later. Both ways of installing it include third-party content, described under [Attribution and license](#attribution-and-license).

### Plugin and Content Manager

1. Open the Plugin and Content Manager from KiCad's project window and click Manage.
2. Add the repository `https://ndoo.github.io/iridium-kicad-lib/repository.json` and save.
3. Select the "Iridium modules" repository in the list at the top, and install the package of the same name from the Libraries tab.
4. Click Apply Pending Changes.

The symbols and footprints are then in the library `PCM_RF_Module_Iridium`; KiCad adds the `PCM_` prefix. The 3D models need no path setting, and the Plugin and Content Manager offers new versions as updates.

### Release zip

Unzip `RF_Module_Iridium-kicad-lib.zip` from [Releases](https://github.com/ndoo/iridium-kicad-lib/releases) to a permanent location, then in KiCad's Preferences menu:

1. Manage Symbol Libraries: add `RF_Module_Iridium.kicad_sym` with the nickname `RF_Module_Iridium`.
2. Manage Footprint Libraries: add `RF_Module_Iridium.pretty` with the nickname `RF_Module_Iridium`.
3. Configure Paths: set `RF_MODULE_IRIDIUM_3DMODEL_DIR` to the unzipped directory.

The two ways use different library names, so a project that moves from one to the other needs its symbols and footprints changed to the new library.

### 3D models

Each footprint lists two 3D models. The one shown, such as `Iridium_9604_Nonfree.step`, has proprietary fonts, logos, approval marks or vendor geometry. The other, such as `Iridium_9604.step`, has none of these and is hidden. To use it, open the placed footprint's properties and, on the 3D Models tab, show that one and hide the `_Nonfree` one. KiCad draws every model that is shown, so keep only one of them shown.

### Migrating from `Iridium_9704`

To migrate from the older `Iridium_9704` library, replace its library entries and the `IRIDIUM_9704_3DMODEL_DIR` path with the ones above, then change the symbol from `Iridium_9704:Iridium_9704` to `RF_Module_Iridium:9704` and the footprint from `Iridium_9704:Iridium_9704` to `RF_Module_Iridium:Iridium_9704`. The footprint is turned 90 degrees counter-clockwise from the older one and has smaller pads: delete and re-create a placed footprint, then turn it 90 degrees clockwise to match its old position.

## Iridium 9603N

Short burst data transceiver, 31.5 x 29.6 x 8.1 mm. [Developers guide](https://cdn.rock7.com/docs/9603-Developers-guide.pdf) (revision 3.1).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-symbol.png" alt="9603N symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-footprint.png" alt="9603N footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-isometric.png" alt="Isometric view of the 9603N 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-top.png" alt="Top view of the 9603N 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-top-bare.png" alt="Top view of the 9603N footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9603N/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9603N/render-rotating.gif" alt="Rotating view of the 9603N 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
</table>

- The footprint is the host side: a Samtec SS4-10-3.50-L-D-K-TR socket, giving 6.0 mm board to board, and two mounting holes. Its origin is the centre of the socket. The module envelope, height limits, U.FL connector and standoff positions are on `Dwgs.User`.
- The pads are 0.17 mm apart, so set the board's minimum clearance to 0.17 mm or less.
- The mounting hardware bonds the module case to GND. Choose the footprint by hardware:

| Footprint | Mounting hardware |
| --- | --- |
| `Iridium_9603N` | Plated 3.73 mm holes for McMaster-Carr 95117A411 nut, 94669A100 spacer and 90272A080 screw |
| `Iridium_9603N_WA-SMSI-M2` | Wuerth WA-SMSI-M2 9774060243 SMT standoffs, taking M2 screws |

- The discontinued 9603 has the same form and pinout, and needs a supply of 4.8 V to 5.2 V instead of 4.5 V to 5.5 V. Its symbol `9603` is derived from `9603N`, and its footprints `Iridium_9603` and `Iridium_9603_WA-SMSI-M2` have the same pads. These footprints name 3D models that do not exist yet, so KiCad shows no module on them and a STEP export warns about the missing file.
- The 3D models carry the 9603N's top and bottom labels. The serial number and IMEI are examples, and the barcodes encode the printed text.
- `Iridium_9603N.step` and `Iridium_9603N_WA-SMSI-M2.step` have open fonts and no CE or GMPCS-MoU mark.

## Iridium 9604

Hybrid LTE-M, Iridium SBD and GNSS module in the u-blox SARA form factor, 16.0 x 26.0 x 2.4 mm. [Data sheet](https://www.groundcontrol.com/wp-content/uploads/2026/07/Iridium-9604-Data-Sheet.pdf) (preliminary, without a pin table).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-symbol.png" alt="9604 symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-footprint.png" alt="9604 footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-isometric.png" alt="Isometric view of the 9604 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-top.png" alt="Top view of the 9604 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-top-bare.png" alt="Top view of the 9604 footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9604/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9604/render-rotating.gif" alt="Rotating view of the 9604 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
</table>

- The pinout comes from Iridium's [9604 Launch Pad schematic](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html), as no official pin table is public. Confirm the supply pins with Iridium: the satellite transmit current is up to 4.5 A, through three `VCC` pins.
- Rule areas around the antenna pads 31 (`ANT_GNSS_SAT`) and 56 (`ANT`) keep out copper pours on the module's layer, and tracks and vias on every layer below. Ground planes below are allowed. KiCad 10.0.1 was found not to report tracks or vias inside them in DRC, so check these by eye.
- Keep the RF lines beyond the pads clear yourself. If the next copper layer is closer than 0.2 mm, also add a void in it under the antenna pads, as u-blox's [SARA-R5 integration manual](https://docs.sparkfun.com/SparkFun_MicroMod_LTE_GNSS_Function_Board_u-blox_SARA-R5/assets/component_documentation/SARA-R5_SysIntegrManual_UBX-19041356.pdf) advises.
- `Iridium_9604.step` has open fonts, the word "iridium" in place of the logo and an empty frame in place of the Data Matrix.

## Iridium 9704

Iridium Certus L-band transceiver, 31.5 x 42.0 mm. [Product page and datasheet](https://www.iridium.com/products/iridium-certus-9704-module).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-symbol.png" alt="9704 symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-footprint.png" alt="9704 footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-isometric.png" alt="Isometric view of the 9704 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-top.png" alt="Top view of the 9704 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-top-bare.png" alt="Top view of the 9704 footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/9704/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/9704/render-rotating.gif" alt="Rotating view of the 9704 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
</table>

- The pads and solder paste windows have the sizes used on Iridium's [9704 Launch Pad](https://iridium.gitlab.io/9704_launch_pad/documentation/hardware_specifications.html): 1.0 x 2.5 mm pads, each with two windows that cover 69% of it.
- Ten ground pads carry 20 stitching vias. The module's two alignment holes are drawn on `Dwgs.User` only.
- Rule areas around the RF pads 3 (`GNSS_RF_OUT`) and 46 (`XCVR_RF`) keep out copper pours on the module's layer, and tracks and vias on every layer below. The 9604 note on DRC applies here too.
- Planes are allowed below the RF pads because the reference layer depends on the stackup. Iridium's user guide (IRDM-5202-UDOC-005, section 3.1) asks for all copper between the RF track and its reference plane to be removed, so add voids on those layers yourself.
- The symbol hides the 30 unconnected pins.
- `Iridium_9704.step` has a plain shield of the same size, open fonts, the word "iridium" in place of the logo, and no CE or GMPCS-MoU mark.

## Repository layout

| Path | Contents |
| --- | --- |
| `modules/<name>/` | Module definition (`module.json`), pad data, 3D model build rules and label generator |
| `tools/` | Shared generators, renderer, checks and fetcher |
| `package/` | Licence files for the release zip, and the metadata of the Plugin and Content Manager package |
| `assets.lock` | Third-party inputs, with their sources, checksums and licences |
| `third_party/` | Fetched inputs; gitignored |
| `out/` | Built library, packages and renders; gitignored |

## Build

The build needs Python 3.13, GNU make, and `7z` or `cabextract`.

```
pip install -r requirements.txt
make
```

| Target | Result |
| --- | --- |
| `make` | Symbols, footprints and 3D models of every module |
| `make footprint symbol` | Symbols and footprints only |
| `make package` | `out/RF_Module_Iridium-kicad-lib.zip` |
| `make pcm` | `out/RF_Module_Iridium-pcm.zip`, the Plugin and Content Manager package; `PCM_VERSION` sets its version |
| `make render` | The images above, in `out/render/`; needs KiCad 10's `kicad-cli` and `rsvg-convert` |
| `make check` | Pad, via and pin counts against each `module.json` |
| `make clean`, `make distclean` | Remove `out/`; `distclean` also removes `third_party/` |

Third-party inputs are downloaded as needed. `MODULES=9704` limits a build to the named modules, and `KICAD_CLI` sets the `kicad-cli` command; `tools/kicad-cli-docker.sh` runs it from the KiCad Docker image.

## Attribution and license

The source in this repository is under the [MIT License](LICENSE). The release zip and the Plugin and Content Manager package also contain third-party content that the MIT License does not cover. Their `REUSE.toml` gives the licence of each file, and whoever distributes them is responsible for that content.

| Source | Used in | Terms |
| --- | --- | --- |
| [KiCad libraries](https://gitlab.com/kicad/libraries) | 9604 footprint and 3D models, 9603N U.FL connector model and Wuerth standoff pads | CC BY-SA 4.0 with the KiCad library exception |
| [Iridium 9604 Launch Pad](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html), schematic IRDM-5220-SCH-001 | 9604 pin names, numbers and types | CC BY-SA 4.0 |
| [Iridium 9704 Launch Pad](https://iridium.gitlab.io/9704_launch_pad/documentation/hardware_specifications.html), design files IRDM-5202-DES-001 | 9704 pad and solder paste dimensions | Measured dimensions only |
| Ground Control RockBLOCK 9704 CAD | 9704 shield | Vendor CAD |
| Iridium logo | 9604 and 9704 labels | Trademark of Iridium Satellite LLC |
| CE and GMPCS-MoU marks | 9603N and 9704 labels | Regulatory marks |
| Arial, Times New Roman | 9603N, 9604 and 9704 labels | Microsoft core fonts EULA |
| Myriad Pro | 9603N and 9704 labels | Adobe commercial font |
| TeX Gyre | Free 9603N and 9604 labels | GUST Font License |
| Source Sans 3, Figtree | Free labels | SIL Open Font License 1.1 |

"Iridium" is a trademark of Iridium Satellite LLC.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding a module, running the checks and opening a pull request. Coding agents should also read [AGENTS.md](AGENTS.md).
