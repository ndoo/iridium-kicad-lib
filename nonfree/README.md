# Nonfree overlay

This directory holds what only the nonfree flavor of the library uses. The default build, `make`, is the free flavor and reads nothing from here; `make FLAVOR=nonfree` adds this overlay. Deleting the directory leaves a tree that still builds the free flavor, which CI checks on every pull request.

The files here are original source under the repository's MIT License, as everywhere else. What makes the flavor nonfree is the inputs they fetch at build time, none of which is committed: no open license covers them, and they belong to the third parties below.

| Input | Owner and terms | Used for |
| --- | --- | --- |
| RockBLOCK 9704 STEP | Ground Control, vendor CAD | 9704 shield can geometry |
| Iridium logo | Trademark of Iridium Satellite LLC | 9604 and 9704 labels |
| CE mark, GMPCS-MoU mark | Regulatory marks | 9603, 9603N and 9704 labels |
| A-Tick mark | Regulatory mark, drawn by `tools/artwork.py` | 9603 label |
| Arial, Times New Roman | Microsoft core fonts EULA | Label text of the 9603, 9603N, 9604 and 9704 |
| Myriad Pro | Adobe commercial font | Label text of the 9603, 9603N and 9704 |

| Path | Contents |
| --- | --- |
| `assets.lock` | The inputs above, with their sources and checksums, in the format of the lock file at the repository root |
| `nonfree.mk` | Make settings of the flavor; the Makefile includes it for `FLAVOR=nonfree` only |
| `modules/<name>/label.py` | Label of a module with the printed label's fonts and marks, on the layout of `modules/<name>/label.py` |
| `modules/<name>/module.mk` | Rules that replace parts of the module's free model, such as the 9704 can |
| `tools/` | Readers for the logo and mark artwork, and the extraction of the can from the vendor STEP |
| `package/` | Additions to the package: `REUSE.toml` annotations, the third-party notice, install text and the PCM metadata |

## Rules

- Anything that names or reads a nonfree input belongs here. `tools/repo_check.py` fails when a file outside this directory names one of the inputs in `assets.lock`, or when a file under `modules/` or `tools/` refers to this directory.
- A module's free and nonfree models have the same file name, `Iridium_<name>.step`, so the footprints are the same in both flavors.
- Whoever distributes the nonfree packages is responsible for the third-party content in them.
