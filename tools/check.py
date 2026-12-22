#!/usr/bin/env python3
"""Check each module.json against tools/module.schema.json and the built library against its expectations.

Usage: python tools/check.py --lib out [--step] --module modules/9704 [--module ...]
"""

import argparse
import json
import os
import re
import sys

from jsonschema import Draft202012Validator

from kicad import LIB, ROOT, footprint_name, load_module, pad_positions


def schema_errors(paths):
    with open(os.path.join(ROOT, "tools", "module.schema.json")) as f:
        validator = Draft202012Validator(json.load(f))
    for path in paths:
        with open(os.path.join(path, "module.json")) as f:
            errors = sorted(validator.iter_errors(json.load(f)), key=lambda e: [str(p) for p in e.absolute_path])
        for error in errors:
            where = ".".join(str(p) for p in error.absolute_path) or "top level"
            yield f"{path}/module.json: {where}: {error.message}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lib", default="out")
    ap.add_argument("--step", action="store_true", help="require each STEP model to exist")
    ap.add_argument("--module", action="append", required=True)
    args = ap.parse_args()

    if problems := list(schema_errors(args.module)):
        sys.exit("\n".join(problems))

    symbol_path = os.path.join(args.lib, f"{LIB}.kicad_sym")
    if not os.path.getsize(symbol_path):
        sys.exit(f"missing or empty {symbol_path}")
    with open(symbol_path) as f:
        symbol_blocks = re.split(r'(?m)^\t\(symbol "', f.read())[1:]
    symbols = {b.split('"', 1)[0]: b for b in symbol_blocks}

    failures = []

    def check_step(label, step_path):
        if os.path.exists(step_path):
            if not os.path.getsize(step_path):
                failures.append(f"{label}: empty {step_path}")
        elif args.step:
            failures.append(f"{label}: missing {step_path}")
        else:
            print(f"{label}: STEP not built, skipped")

    for path in args.module:
        module = load_module(path)
        name = module["name"]

        # A module's variants are footprints with their own models
        for variant in [None, *module["footprint"].get("variants", {})]:
            fp_name = footprint_name(module, variant)
            footprint_path = os.path.join(args.lib, f"{LIB}.pretty", f"{fp_name}.kicad_mod")
            if not os.path.exists(footprint_path) or not os.path.getsize(footprint_path):
                failures.append(f"missing or empty {footprint_path}")
            else:
                with open(footprint_path) as f:
                    content = f.read()
                pads = len(re.findall(r'\(pad "[^"]+" smd', content))
                models = re.findall(r'\(model "([^"]*)"', content)
                if [m.rsplit("/", 1)[-1] for m in models] != [f"{fp_name}.step"]:
                    failures.append(f"{fp_name}: must list one 3D model, {fp_name}.step (KLC F9.3)")
                if " smd rect" in content:
                    failures.append(f"{fp_name}: rectangular SMD pad; use a rounded rectangle (KLC F6.3)")
                spec = module["footprint"].get("variants", {}).get(variant, {})
                want = (spec.get("expect") or module["footprint"]["expect"])["smd"]
                if pads != want:
                    failures.append(f"{fp_name}: expected {want} numbered pads, got {pads}")
                at = pad_positions(content)
                for number, want_at in (spec.get("expect_pads") or module["footprint"].get("expect_pads", {})).items():
                    if at.get(number) != tuple(want_at):
                        failures.append(f"{fp_name}: pad {number} at {at.get(number)}, expected {want_at}")

            if module["model"]:
                check_step(fp_name, os.path.join(args.lib, f"{LIB}.3dshapes", f"{fp_name}.step"))

        block = symbols.get(name)
        if block is None:
            failures.append(f"{name}: symbol missing from {symbol_path}")
        else:
            entries = block.count("(pin ")
            want = 0 if "extends" in module else module["symbol"]["expect_pin_entries"]
            if entries != want:
                failures.append(f"{name}: expected {want} symbol pin entries, got {entries}")

    if failures:
        sys.exit("\n".join(failures))
    print("check OK")


if __name__ == "__main__":
    main()
