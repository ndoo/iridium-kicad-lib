#!/usr/bin/env python3
"""Compare two built libraries and list the modules whose images need rendering.

Usage: python tools/compare.py --base out-base --head out --module modules/9704 [--module ...]
       python tools/compare.py --exact --base out/repro --head out

Prints "full=<modules>" (the default footprint or its STEP differs) and "symbol=<modules>"
(only the symbol differs) in GITHUB_OUTPUT format. --summary appends a Markdown report.
--exact compares every library file instead and exits 1 on a difference.
"""

import argparse
import difflib
import glob
import hashlib
import os
import re
import sys

from kicad import LIB, footprint_name, load_module

DIFF_LINES = 300


def step_digest(path):
    """Hash of a STEP file that ignores the header, entity numbers and the order of the styles."""
    with open(path) as f:
        data = f.read().split("\nDATA;\n", 1)[1].rsplit("ENDSEC;", 1)[0]
    entities = {int(n): re.sub(r"\s+", "", body)
                for n, body in re.findall(r"^#(\d+) = (.*?);$", data, re.M | re.S)}
    digests = {}

    def digest(number):
        if number not in digests:
            body = entities[number]
            refs = [digest(int(n)) for n in re.findall(r"#(\d+)", body)]
            # Open CASCADE writes these references in a different order on every run
            if body.startswith("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION"):
                refs.sort()
            text = re.sub(r"#\d+", "#", body) + "|" + ",".join(refs)
            digests[number] = hashlib.sha256(text.encode()).hexdigest()
        return digests[number]

    return hashlib.sha256("".join(sorted({digest(n) for n in entities})).encode()).hexdigest()


def read(path):
    """File text, or the digest of a STEP file; None when the file is missing."""
    if not os.path.exists(path):
        return None
    if path.endswith(".step"):
        return step_digest(path)
    with open(path) as f:
        return f.read()


def symbol_blocks(lib):
    text = read(os.path.join(lib, f"{LIB}.kicad_sym")) or ""
    return {b.split('"', 1)[0]: b for b in re.split(r'(?m)^\t\(symbol "', text)[1:]}


def library_files(lib):
    patterns = (f"{LIB}.kicad_sym", f"{LIB}.pretty/*.kicad_mod", f"{LIB}.3dshapes/*.step")
    return {os.path.relpath(p, lib) for pattern in patterns for p in glob.glob(os.path.join(lib, pattern))}


def exact(base, head):
    files = library_files(base) | library_files(head)
    if not files:
        sys.exit(f"compare: no library files under {base} or {head}")
    different = [f for f in sorted(files) if read(os.path.join(base, f)) != read(os.path.join(head, f))]
    if different:
        sys.exit("\n".join(f"compare: {f} differs" for f in different))
    print(f"compare: {len(files)} files match")


def unified(name, old, new):
    lines = list(difflib.unified_diff((old or "").splitlines(), (new or "").splitlines(),
                                      f"base/{name}", f"head/{name}", lineterm="", n=2))
    if len(lines) > DIFF_LINES:
        lines = lines[:DIFF_LINES] + [f"... {len(lines) - DIFF_LINES} more lines"]
    return f"<details><summary>{name}</summary>\n\n```diff\n" + "\n".join(lines) + "\n```\n\n</details>\n"


def compare_module(base, head, base_symbols, head_symbols, module):
    """Return the changed outputs of a module, what to render, and the text diffs."""
    changed, diffs = [], []
    name, fp_name = module["name"], footprint_name(module)
    base_symbol, head_symbol = base_symbols.get(name), head_symbols.get(name)
    if base_symbol != head_symbol:
        changed.append("symbol")
        diffs.append(unified(f"{name} symbol", base_symbol, head_symbol))

    # The footprint name alone or with a variant or _Nonfree suffix
    own = re.compile(rf"{re.escape(fp_name)}(_.*)?\.(kicad_mod|step)")
    files = sorted(f for f in library_files(base) | library_files(head) if own.fullmatch(os.path.basename(f)))
    for path in files:
        old, new = read(os.path.join(base, path)), read(os.path.join(head, path))
        if old != new:
            file = os.path.basename(path)
            changed.append(file)
            if file.endswith(".kicad_mod"):
                diffs.append(unified(file, old, new))

    if {f"{fp_name}.kicad_mod", f"{fp_name}_Nonfree.step"} & set(changed):
        render = "full"
    else:
        render = "symbol" if "symbol" in changed else ""
    return changed, render, diffs


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--exact", action="store_true", help="exit 1 unless every library file matches")
    ap.add_argument("--summary", help="Markdown file to append the report to")
    ap.add_argument("--module", action="append", default=[])
    args = ap.parse_args()
    if args.exact:
        exact(args.base, args.head)
        return

    base_symbols, head_symbols = symbol_blocks(args.base), symbol_blocks(args.head)
    renders = {"full": [], "symbol": []}
    rows, all_diffs = [], []
    for path in args.module:
        spec = load_module(path)
        changed, render, diffs = compare_module(args.base, args.head, base_symbols, head_symbols, spec)
        if not spec["model"]:
            render = ""
        module = os.path.basename(os.path.normpath(path))
        if render:
            renders[render].append(module)
        rows.append(f"| {module} | {', '.join(changed) or 'none'} | "
                    f"{ {'full': 'all images', 'symbol': 'symbol', '': 'none'}[render]} |")
        all_diffs += diffs

    if args.summary:
        with open(args.summary, "a") as f:
            f.write("### Changes in the built library\n\n| Module | Changed outputs | Rendered |\n| --- | --- | --- |\n"
                    + "\n".join(rows) + "\n\n" + "\n".join(all_diffs))
    for kind, modules in renders.items():
        print(f"{kind}={' '.join(modules)}")


if __name__ == "__main__":
    main()
