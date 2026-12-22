# Iridium modules KiCad library

KiCad symbols, footprints and 3D models for Iridium satellite transceiver modules. This repository holds the source that generates the library.

| Symbol | Module | Package |
| --- | --- | --- |
| [`9602N`](#iridium-9602n) | Iridium 9602N SBD transceiver | 2x10 board-to-board socket and two MMCX plugs, 41.0 x 45.0 mm module |
| [`9602`](#iridium-9602n) | Iridium 9602 SBD transceiver, discontinued | As the 9602N |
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
| Iridium modules | Free: built from openly licensed inputs only, with plain lettering in place of logos and marks |
| Iridium modules (nonfree) | Nonfree: with the logos, approval marks and fonts of the printed labels, and the 9704 shield can from vendor CAD |

Both packages have the same symbols and footprints in the library `PCM_RF_Module_Iridium`, with the same file names, so a design works with either. Install one of them: to change, uninstall the first and install the other. The images below show the free 3D models, and the last row of each table the nonfree ones.

Each [release](https://github.com/ndoo/iridium-kicad-lib/releases) also has a zip of each flavor for manual installation, with instructions in its `INSTALL.txt`.

## Iridium 9602N

Short burst data transceiver with a GPS antenna pass-through, 41.0 x 45.0 x 13.0 mm. [Developers guide](https://nearspace.ru/doc/Iridium-9602-SBD-Transceiver-Product-Developers-Guide.pdf) (9602, revision 6.0).

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-symbol.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-symbol.png" alt="9602N symbol" width="280"></a><br><sub>Symbol</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-footprint.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-footprint.png" alt="9602N footprint" width="280"></a><br><sub>Footprint</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-isometric.png" alt="Isometric view of the 9602N 3D model" width="280"></a><br><sub>Isometric</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-top.png" alt="Top view of the 9602N 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-top-bare.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-top-bare.png" alt="Top view of the 9602N footprint without the 3D model" width="280"></a><br><sub>Top, without model</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602N/render-rotating.gif" alt="Rotating view of the 9602N 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-isometric.png" alt="Isometric view of the nonfree 9602N 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-top.png" alt="Top view of the nonfree 9602N 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602N/render-rotating.gif" alt="Rotating view of the nonfree 9602N 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

- The footprint is the host side, with the parts the developer's guide names: a Samtec CLP-110-02-L-D socket for the module's 2x10 1.27 mm header, two Samtec MMCX-P-P-H-ST-TH1 through-hole plugs for the `ANT` and `GPS` jacks, and two plated 3.2 mm mounting holes. The socket pads are those of KiCad's `PinSocket_2x10_P1.27mm_Vertical_SMD` footprint, so the origin is the center of its pads, and the plug pads those of KiCad's `MMCX_Molex_73415-1471_Vertical`, which has the land pattern of the Samtec plug.
- The casework seats on the host board, so the module envelope is the courtyard. The connector pocket of the casework is on `F.Fab`, as its wall and the line 0.7 mm outside it where the casework meets the board, and the outline 1 mm inside the wall that host parts must stay inside is on `Dwgs.User`. Iridium's guide asks for an exposed ground plane under the casework, which the footprint has as one pad without solder mask over the area the casework meets, and for 7 lb-in on the mounting screws.
- The plug height sets how the module seats: the Samtec plug stands 4.35 mm above the board. Wuerth 66014002121503 (4.5 mm) and Amphenol 908-21103 (4.45 mm) fit the same pads and stand 0.15 mm and 0.10 mm higher.
- The casework pad, the mounting pads and the body legs of the plugs are pad `SH`, pin `SHIELD` in the symbol, which connects to ground.
- The 3D model is drawn for this library from the dimensions in Iridium's guide and in the label drawings filed with the FCC. It has the two casework shells with the module's board between them, the screws that hold them together, and label plates with the thickness of the label material named in the drawings. The module's MMCX jacks follow the print of the Samtec MMCX-J-P-H-ST jack, which matches the jacks in the drawings' casework views. The heights of the casework steps and of the board are estimates. The top of the casework has "iridium" recessed in an open font, and the Iridium logo in the nonfree model.
- The discontinued 9602 has the same pinout and pads. Its footprint, `Iridium_9602`, loads the same 3D model with the labels of the 9602.

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-isometric.png" alt="Isometric view of the 9602 3D model" width="280"></a><br><sub>Isometric</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-top.png" alt="Top view of the 9602 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9602/render-rotating.gif" alt="Rotating view of the 9602 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-isometric.png" alt="Isometric view of the nonfree 9602 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-top.png" alt="Top view of the nonfree 9602 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9602/render-rotating.gif" alt="Rotating view of the nonfree 9602 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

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

- The discontinued 9603 has the same pinout and pads, and needs a supply of 4.8 V to 5.2 V instead of 4.5 V to 5.5 V. Its footprints, `Iridium_9603` and `Iridium_9603_WA-SMSI-M2`, load the same 3D models with the labels of the 9603.

<table>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-isometric.png" alt="Isometric view of the 9603 3D model" width="280"></a><br><sub>Isometric</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-top.png" alt="Top view of the 9603 3D model" width="280"></a><br><sub>Top</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/free/9603/render-rotating.gif" alt="Rotating view of the 9603 3D model" width="280"></a><br><sub>Rotating</sub></td>
  </tr>
  <tr>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-isometric.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-isometric.png" alt="Isometric view of the nonfree 9603 3D model" width="280"></a><br><sub>Isometric, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-top.png"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-top.png" alt="Top view of the nonfree 9603 3D model" width="280"></a><br><sub>Top, nonfree</sub></td>
    <td width="33%" align="center"><a href="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-rotating.gif"><img src="https://ndoo.github.io/iridium-kicad-lib/nonfree/9603/render-rotating.gif" alt="Rotating view of the nonfree 9603 3D model" width="280"></a><br><sub>Rotating, nonfree</sub></td>
  </tr>
</table>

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

## Build

```
make venv
make
```

This builds the free flavor in `out/free/`. [docs/BUILD.md](docs/BUILD.md) lists the requirements, targets, flavors and the repository layout, and [docs/KLC.md](docs/KLC.md) records the KLC compliance and its accepted exceptions.

## Attribution and license

The source in this repository is under the [MIT License](LICENSE). The packages also contain third-party content that it does not cover, and the nonfree ones contain content that no open license covers. Each package's `REUSE.toml` gives the license of each file, and whoever distributes a package is responsible for that content.

| Source | Used in | Terms | Free | Nonfree |
| --- | --- | --- | :-: | :-: |
| [KiCad libraries](https://gitlab.com/kicad/libraries) | 9604 footprint and 3D model, 9602, 9602N, 9603 and 9603N socket footprints, 9602 and 9602N MMCX plug pads, U.FL connector model and Wuerth standoff pads | CC BY-SA 4.0 with the KiCad library exception | ✓ | ✓ |
| [Iridium 9604 Launch Pad](https://iridium.gitlab.io/9604_launch_pad/documentation/hardware_specifications.html), schematic IRDM-5220-SCH-001 | 9604 pin names, numbers and types | CC BY-SA 4.0 | ✓ | ✓ |
| [Iridium 9704 Launch Pad](https://iridium.gitlab.io/9704_launch_pad/documentation/hardware_specifications.html), design files IRDM-5202-DES-001 | 9704 pad and solder paste dimensions | Measured dimensions only | ✓ | ✓ |
| TeX Gyre | 9603, 9603N and 9604 labels | GUST Font License | ✓ | |
| Source Sans 3, Figtree | 9602, 9602N, 9603, 9603N, 9604 and 9704 labels | SIL Open Font License 1.1 | ✓ | |
| Ground Control RockBLOCK 9704 CAD | 9704 shield | Vendor CAD | | ✓ |
| Iridium logo | 9604 and 9704 labels, 9602 and 9602N casework | Trademark of Iridium Satellite LLC | | ✓ |
| CE and GMPCS-MoU marks | 9603, 9603N and 9704 labels | Regulatory marks | | ✓ |
| 9602 and 9602N label drawings C7893-AW-002, C7893-AW-003 and P2049-AW-001, from the FCC filings Q639602 and Q639603N | 9602 and 9602N label artwork: text in TheMix and Myriad Pro, and the approval marks | Copyright Cambridge Consultants Limited; fonts and marks of their owners | | ✓ |
| A-Tick mark | 9603 label | Regulatory mark | | ✓ |
| Arial, Times New Roman | 9602, 9602N, 9603, 9603N, 9604 and 9704 labels | Microsoft core fonts EULA | | ✓ |
| Myriad Pro | 9603, 9603N and 9704 labels | Adobe commercial font | | ✓ |

"Iridium" is a trademark of Iridium Satellite LLC.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for running the checks and opening a pull request, and [docs/MODULES.md](docs/MODULES.md) for adding a module. Coding agents should also read [AGENTS.md](AGENTS.md).
