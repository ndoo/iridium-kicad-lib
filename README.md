# Iridium modules KiCad library

KiCad symbols, footprints and 3D models for Iridium satellite transceiver modules. This repository holds the source that generates the library.

| Symbol | Module | Package |
| --- | --- | --- |
| [`9603N`](#iridium-9603n) | Iridium 9603N SBD transceiver | 2x10 board-to-board socket, 29.6 x 31.5 mm module |
| [`9603`](#iridium-9603n) | Iridium 9603 SBD transceiver, discontinued | As the 9603N |
| [`9604`](#iridium-9604) | Iridium 9604 hybrid LTE-M, Iridium SBD and GNSS module | 96-pad LGA, 16.0 x 26.0 mm |
| [`9704`](#iridium-9704) | Iridium Certus 9704 L-band transceiver | 88-pad LGA, 31.5 x 42.0 mm |

## Installation

In KiCad 10 or later:

1. Open the Plugin and Content Manager and click Manage.
2. Add the repository `https://ndoo.github.io/iridium-kicad-lib/repository.json`.
3. Select the "Iridium modules" repository, install one of its two packages and click Apply Pending Changes.

| Package | 3D models |
| --- | --- |
| Iridium modules | Nonfree: with the logos, approval marks and fonts of the printed labels, and the 9704 shield can from vendor CAD |
| Iridium modules (free) | Free: built from openly licensed inputs only, with plain lettering in place of logos and marks |

Both packages have the same symbols and footprints in the library `PCM_RF_Module_Iridium`, with the same file names, so a design works with either. Install one of them: to change, uninstall the first and install the other. The images below show the free 3D models, and the last row of each table the nonfree ones.

Each [release](https://github.com/ndoo/iridium-kicad-lib/releases) also has a zip of each flavor for manual installation, with instructions in its `INSTALL.txt`.

## Iridium 9603N

Short burst data transceiver, 31.5 x 29.6 x 8.1 mm. [Developers guide](https://cdn.rock7.com/docs/9603-Developers-guide.pdf) (revision 3.1).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-symbol.png" alt="9603N symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-footprint.png" alt="9603N footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-isometric.png" alt="Isometric view of the 9603N 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-top.png" alt="Top view of the 9603N 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-top-bare.png" alt="Top view of the 9603N footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603N/render-rotating.gif" alt="Rotating view of the 9603N 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-isometric.png" alt="Isometric view of the nonfree 9603N 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-top.png" alt="Top view of the nonfree 9603N 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603N/render-rotating.gif" alt="Rotating view of the nonfree 9603N 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

- The footprint is the host side: a Samtec SS4-10-3.50-L-D-K-TR socket, giving 6.0 mm board to board, and two mounting holes. The socket is KiCad's `Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket` footprint, copied unchanged, so the origin is the center of its pads. The module envelope and height limits are on `Dwgs.User`.
- The pads are 0.17 mm apart, so set the board's minimum clearance to 0.17 mm or less.
- The mounting hardware bonds the module case to the host board. The mounting pads are pad `SH`, pin `SHIELD` in the symbol, which Iridium's developer's guide connects to ground. Choose the footprint by hardware:

| Footprint | Mounting hardware |
| --- | --- |
| `Iridium_9603N` | Plated 3.73 mm holes for McMaster-Carr 95117A411 nut, 94669A100 spacer and 90272A080 screw |
| `Iridium_9603N_WA-SMSI-M2` | Wuerth WA-SMSI-M2 9774060243 SMT standoffs, taking M2 screws |

- The discontinued 9603 has the same pinout and pads, and needs a supply of 4.8 V to 5.2 V instead of 4.5 V to 5.5 V. Its footprints have no 3D model yet.

## Iridium 9604

Hybrid LTE-M, Iridium SBD and GNSS module in the u-blox SARA form factor, 16.0 x 26.0 x 2.4 mm. [Data sheet](https://www.groundcontrol.com/wp-content/uploads/2026/07/Iridium-9604-Data-Sheet.pdf) (preliminary, without a pin table).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-symbol.png" alt="9604 symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-footprint.png" alt="9604 footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-isometric.png" alt="Isometric view of the 9604 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-top.png" alt="Top view of the 9604 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-top-bare.png" alt="Top view of the 9604 footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9604/render-rotating.gif" alt="Rotating view of the 9604 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-isometric.png" alt="Isometric view of the nonfree 9604 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-top.png" alt="Top view of the nonfree 9604 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9604/render-rotating.gif" alt="Rotating view of the nonfree 9604 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

- The pinout comes from Iridium's [9604 Launch Pad schematic](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html), as no official pin table is public. Confirm the supply pins with Iridium: the satellite transmit current is up to 4.5 A, through three `VCC` pins.
- Rule areas around the antenna pads 31 (`ANT_GNSS_SAT`) and 56 (`ANT`) keep out copper pours on the module's layer, and tracks and vias on the layers below. KiCad 10.0.1 was found not to report tracks or vias inside them in DRC, so check these by eye.
- Keep the RF lines beyond the pads clear yourself. If the next copper layer is closer than 0.2 mm, also add a void in it under the antenna pads, as u-blox's [SARA-R5 integration manual](https://docs.sparkfun.com/SparkFun_MicroMod_LTE_GNSS_Function_Board_u-blox_SARA-R5/assets/component_documentation/SARA-R5_SysIntegrManual_UBX-19041356.pdf) advises.

## Iridium 9704

Iridium Certus L-band transceiver, 31.5 x 42.0 mm. [Product page and datasheet](https://www.iridium.com/products/iridium-certus-9704-module).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-symbol.png" alt="9704 symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-footprint.png" alt="9704 footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-isometric.png" alt="Isometric view of the 9704 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-top.png" alt="Top view of the 9704 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-top-bare.png" alt="Top view of the 9704 footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9704/render-rotating.gif" alt="Rotating view of the 9704 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-isometric.png" alt="Isometric view of the nonfree 9704 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-top.png" alt="Top view of the nonfree 9704 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9704/render-rotating.gif" alt="Rotating view of the nonfree 9704 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

- The pads and solder paste windows have the sizes used on Iridium's [9704 Launch Pad](https://iridium.gitlab.io/9704_launch_pad/documentation/hardware_specifications.html).
- Ten ground pads carry 20 stitching vias. The module's two alignment holes are drawn on `Dwgs.User` only.
- The RF pads 3 (`GNSS_RF_OUT`) and 46 (`XCVR_RF`) have the same rule areas as the 9604's antenna pads, with the same DRC limit.
- Iridium's user guide (IRDM-5202-UDOC-005, section 3.1) asks for all copper between the RF track and its reference plane to be removed. Add voids on those layers yourself, as they depend on the stackup.
- The symbol hides the 30 unconnected pins.

## Repository layout

| Path | Contents |
| --- | --- |
| `modules/<name>/` | Module definition (`module.json`), pad data, 3D model build rules and label generator |
| `tools/` | Shared generators, renderer, checks and fetcher |
| `package/` | License files, install text and metadata for the packages |
| `nonfree/` | [Overlay](nonfree/README.md) for the nonfree flavor: its inputs, label artwork and package files |
| `library.json` | Library name and the path variable of the 3D models |
| `docs/` | [KLC compliance](docs/KLC.md) and its accepted exceptions, which `klc-exceptions.json` lists for the checker |
| `assets.lock` | Third-party inputs of the free flavor, with their sources, checksums and licenses |
| `third_party/` | Fetched inputs; gitignored |
| `out/<flavor>/` | Built library, packages and renders; gitignored |

## Build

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
| `make render` | The images above, in `out/free/render/`; needs KiCad 10's `kicad-cli` and `rsvg-convert` |
| `make check` | Each `module.json` against its schema, and the pad, via and pin counts against it |
| `make clean`, `make distclean` | Remove `out/`; `distclean` also removes `third_party/` |

The default build is the free flavor, which reads nothing from `nonfree/` and downloads openly licensed inputs only. `FLAVOR=nonfree` with any target builds the nonfree flavor in `out/nonfree/`, from the inputs in `nonfree/assets.lock` as well.

Third-party inputs are downloaded as needed. `MODULES=9704` limits a build to the named modules, and `KICAD_CLI` sets the `kicad-cli` command; `tools/kicad-cli-docker.sh` runs it from the KiCad Docker image.

## Attribution and license

The source in this repository is under the [MIT License](LICENSE). The packages also contain third-party content that it does not cover, and the nonfree ones contain content that no open license covers. Each package's `REUSE.toml` gives the license of each file, and whoever distributes a package is responsible for that content.

| Source | Used in | Terms | Free | Nonfree |
| --- | --- | --- | :-: | :-: |
| [KiCad libraries](https://gitlab.com/kicad/libraries) | 9604 footprint and 3D model, 9603N socket footprint, U.FL connector model and Wuerth standoff pads | CC BY-SA 4.0 with the KiCad library exception | ✓ | ✓ |
| [Iridium 9604 Launch Pad](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html), schematic IRDM-5220-SCH-001 | 9604 pin names, numbers and types | CC BY-SA 4.0 | ✓ | ✓ |
| [Iridium 9704 Launch Pad](https://iridium.gitlab.io/9704_launch_pad/documentation/hardware_specifications.html), design files IRDM-5202-DES-001 | 9704 pad and solder paste dimensions | Measured dimensions only | ✓ | ✓ |
| TeX Gyre | 9603N and 9604 labels | GUST Font License | ✓ | |
| Source Sans 3, Figtree | 9603N, 9604 and 9704 labels | SIL Open Font License 1.1 | ✓ | |
| Ground Control RockBLOCK 9704 CAD | 9704 shield | Vendor CAD | | ✓ |
| Iridium logo | 9604 and 9704 labels | Trademark of Iridium Satellite LLC | | ✓ |
| CE and GMPCS-MoU marks | 9603N and 9704 labels | Regulatory marks | | ✓ |
| Arial, Times New Roman | 9603N, 9604 and 9704 labels | Microsoft core fonts EULA | | ✓ |
| Myriad Pro | 9603N and 9704 labels | Adobe commercial font | | ✓ |

"Iridium" is a trademark of Iridium Satellite LLC.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding a module, running the checks and opening a pull request. Coding agents should also read [AGENTS.md](AGENTS.md).
