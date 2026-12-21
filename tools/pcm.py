#!/usr/bin/env python3
"""Build the KiCad Plugin and Content Manager (PCM) package, and the repository files that list it.

  package     the built library as a PCM zip, with its model paths and footprint links
              changed to the places where KiCad installs a package
  repository  repository.json and packages.json for the PCM zips of the published releases

Usage:
  python tools/pcm.py package --lib out/free --version 1.2.3 --metadata package/pcm-metadata.json \\
      --reuse package/REUSE.toml ... --licenses LICENSE.txt ... --out PACKAGE.zip
  python tools/pcm.py repository --releases RELEASES.json --url https://example.org/lib --out DIR
RELEASES.json is the answer of GitHub's "list releases" API. Every release asset named <library>-pcm.zip or
<library>-<flavor>-pcm.zip is listed, as a version of the package that its metadata.json identifies.
"""

import argparse
import glob
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from datetime import datetime

from kicad import LIB, MODEL_DIR_VAR

ASSET = re.compile(rf"{re.escape(LIB)}(-[a-z]+)?-pcm\.zip")
SCHEMA = "https://go.kicad.org/pcm/schemas/v2"
# Prefix KiCad gives the nicknames of installed libraries by default
NICKNAME = f"PCM_{LIB}"


def dump(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def replace(text, old, new, path):
    if old not in text:
        sys.exit(f"pcm: no {old} in {path}")
    return text.replace(old, new)


def main_package(args):
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,6}", args.version):
        sys.exit(f"pcm: version {args.version!r} is not major.minor.patch")
    with open(args.metadata) as f:
        metadata = json.load(f)
    metadata["versions"] = [{"version": args.version, "status": "stable", "kicad_version": "10.0"}]
    models = f"${{KICAD10_3RD_PARTY}}/3dmodels/{metadata['identifier'].replace('.', '_')}"
    files = {"metadata.json": dump(metadata)}

    symbols = os.path.join(args.lib, f"{LIB}.kicad_sym")
    with open(symbols) as f:
        files[f"symbols/{LIB}.kicad_sym"] = replace(f.read(), f'"{LIB}:', f'"{NICKNAME}:', symbols).encode()
    for path in glob.glob(os.path.join(args.lib, f"{LIB}.pretty", "*.kicad_mod")):
        with open(path) as f:
            text = replace(f.read(), f"${{{MODEL_DIR_VAR}}}", models, path)
        files[f"footprints/{LIB}.pretty/{os.path.basename(path)}"] = text.encode()
    for path in glob.glob(os.path.join(args.lib, f"{LIB}.3dshapes", "*.step")):
        with open(path, "rb") as f:
            files[f"3dmodels/{LIB}.3dshapes/{os.path.basename(path)}"] = f.read()

    # KiCad extracts only the package directories, so the licenses go into resources/
    reuse = ""
    for path in args.reuse:
        with open(path) as f:
            reuse += f.read()
    for old, new in ((f'"{LIB}.kicad_sym"', f'"symbols/{LIB}.kicad_sym"'), (f'"{LIB}.pretty/', f'"footprints/{LIB}.pretty/'),
                     (f'"{LIB}.3dshapes/', f'"3dmodels/{LIB}.3dshapes/'), (', "INSTALL.txt"', "")):
        reuse = replace(reuse, old, new, args.reuse[0])
    files["resources/REUSE.toml"] = reuse.encode()
    for path in args.licenses:
        with open(path, "rb") as f:
            files[f"resources/LICENSES/{os.path.basename(path)}"] = f.read()

    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name])
    print(f"wrote {args.out}, version {args.version}, {len(files)} files")


def main_repository(args):
    with open(args.releases) as f:
        releases = [r for r in json.load(f) if not r["draft"] and not r["prerelease"]]
    releases.sort(key=lambda r: r["published_at"], reverse=True)
    found, updated = {}, None
    names = [ASSET.fullmatch(a["name"]) for r in releases for a in r["assets"]]
    # Releases from before the flavors hold third-party content under the default identifier
    flavored = any(m and m.group(1) for m in names)
    for release in releases:
        for asset in release["assets"]:
            match = ASSET.fullmatch(asset["name"])
            if not match or (flavored and not match.group(1)):
                continue
            with urllib.request.urlopen(asset["browser_download_url"]) as response:
                data = response.read()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                metadata = json.loads(z.read("metadata.json"))
                install_size = sum(i.file_size for i in z.infolist())
            # The newest release describes the package
            package = found.setdefault(metadata["identifier"], metadata | {"versions": []})
            updated = updated or datetime.fromisoformat(release["published_at"])
            package["versions"].append(metadata["versions"][0] | {
                "download_url": asset["browser_download_url"],
                "download_sha256": hashlib.sha256(data).hexdigest(),
                "download_size": len(data),
                "install_size": install_size,
            })
    if not found:
        print("pcm: no published release has a PCM package, so there is no repository to write")
        return
    listed = [found[identifier] for identifier in sorted(found)]
    packages = dump({"packages": listed})
    timestamp = int(updated.timestamp())
    repository = dump({
        "$schema": SCHEMA,
        "schema_version": 2,
        "name": listed[0]["name"],
        "maintainer": listed[0]["author"],
        "packages": {
            # The query keeps a cached older file from being paired with a newer repository.json
            "url": f"{args.url.rstrip('/')}/packages.json?t={timestamp}",
            "sha256": hashlib.sha256(packages).hexdigest(),
            "update_timestamp": timestamp,
            "update_time_utc": updated.strftime("%Y-%m-%d %H:%M:%S"),
        },
    })
    for name, content in (("packages.json", packages), ("repository.json", repository)):
        with open(os.path.join(args.out, name), "wb") as f:
            f.write(content)
    for package in listed:
        print(f"pcm: {package['identifier']}: versions {', '.join(v['version'] for v in package['versions'])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("package")
    p.add_argument("--lib", default="out", help="directory with the built library")
    p.add_argument("--version", required=True)
    p.add_argument("--metadata", required=True, help="the package's metadata, without its versions")
    p.add_argument("--reuse", nargs="+", required=True, help="REUSE.toml of the library zip, in parts that are joined")
    p.add_argument("--licenses", nargs="+", required=True, help="license texts to include")
    p.add_argument("--out", required=True)
    p = sub.add_parser("repository")
    p.add_argument("--releases", required=True, help="JSON list of GitHub releases")
    p.add_argument("--url", required=True, help="address the files are served from")
    p.add_argument("--out", required=True, help="existing output directory")
    args = ap.parse_args()
    (main_package if args.cmd == "package" else main_repository)(args)


if __name__ == "__main__":
    main()
