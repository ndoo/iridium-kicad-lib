#!/usr/bin/env python3
"""Run the KLC footprint and symbol checks against the exceptions in klc-exceptions.json.

Needs a checkout of kicad-library-tools; pass its library_utils directory as --klc.
An error that no exception covers fails the run, and so does an exception that no error needs.

Usage:
  python tools/klc_check.py --klc DIR [--lib out]
  python tools/klc_check.py --doc docs/KLC.md [--write]   compare or rewrite the exception table
"""

import argparse
import json
import os
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
EXCEPTIONS = ROOT / "klc-exceptions.json"
BEGIN, END = "<!-- exceptions:begin -->", "<!-- exceptions:end -->"


def load_exceptions():
    with open(EXCEPTIONS) as f:
        return json.load(f)


def covers(exception, rule, footprint, entry):
    return (exception["rule"] == rule and fnmatchcase(footprint, exception["footprints"])
            and entry.message == exception["message"]
            and ("extras" not in exception
                 or all(any(fnmatchcase(extra, pattern) for pattern in exception["extras"]) for extra in entry.extras)))


def check_footprints(klc, files, exceptions):
    sys.path[:0] = [str(klc / "klc-check"), str(klc / "common")]
    from kicad_mod import KicadMod
    from rulebase import Severity
    from rules_footprint import get_all_footprint_rules

    failures, warnings, used = 0, [], set()
    for path in files:
        kicad_mod = KicadMod(str(path))
        for name, mod in get_all_footprint_rules().items():
            rule = mod.Rule(kicad_mod, SimpleNamespace())
            rule.check()
            for entry in rule.logEntries:
                if entry.severity == Severity.WARNING:
                    warnings.append(f"{path.stem}: {name}: {entry.message}")
                if entry.severity != Severity.ERROR:
                    continue
                match = next((i for i, e in enumerate(exceptions) if covers(e, name, path.stem, entry)), None)
                if match is not None:
                    used.add(match)
                    print(f"{path.name}: {name}: expected: {entry.message}")
                    continue
                failures += 1
                print(f"{path.name}: {name}: {entry.message}")
                for extra in entry.extras:
                    print(f"    {extra}")
    for i, exception in enumerate(exceptions):
        if i not in used:
            failures += 1
            print(f"klc-exceptions.json: no error needs the {exception['rule']} exception "
                  f"\"{exception['message']}\" for {exception['footprints']}")
    return failures, warnings


def report_warnings(warnings):
    for warning in warnings:
        print(f"warning: {warning}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and warnings:
        with open(summary, "a") as f:
            f.write("### KLC warnings\n\n" + "".join(f"- {w}\n" for w in warnings))


def check_symbols(klc, files, footprint_dir):
    cmd = [sys.executable, str(klc / "klc-check" / "check_symbol.py"), "--nocolor", "-w", "-vv"]
    cmd += ["--footprints", str(footprint_dir)]
    return subprocess.run(cmd + [str(f) for f in files]).returncode != 0


def exception_table(exceptions):
    rows = ["| Rule | Footprints | Checker message | Reason |", "| --- | --- | --- | --- |"]
    for e in exceptions:
        rows.append(f"| {e['rule']} | `{e['footprints']}` | {e['message'].replace('|', '&#124;')} | {e['reason']} |")
    return "\n".join(rows)


def main_doc(path, write):
    text = path.read_text()
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        sys.exit(f"{path}: needs one {BEGIN} and one {END}")
    head, rest = text.split(BEGIN)
    new = f"{head}{BEGIN}\n{exception_table(load_exceptions())}\n{END}{rest.split(END)[1]}"
    if new == text:
        print(f"{path}: exception table is current")
    elif write:
        path.write_text(new)
        print(f"{path}: exception table rewritten")
    else:
        sys.exit(f"{path}: exception table differs from klc-exceptions.json; run: python tools/klc_check.py --doc {path} --write")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--klc", type=Path, help="kicad-library-tools/library_utils directory")
    ap.add_argument("--lib", type=Path, default=Path("out"))
    ap.add_argument("--doc", type=Path, help="Markdown file holding the exception table; skips the checks")
    ap.add_argument("--write", action="store_true", help="with --doc, rewrite the table")
    args = ap.parse_args()
    if args.doc:
        return main_doc(args.doc, args.write)
    if not args.klc:
        ap.error("--klc is required")

    footprints = sorted(args.lib.glob("*.pretty/*.kicad_mod"))
    symbols = sorted(args.lib.glob("*.kicad_sym"))
    if not footprints or not symbols:
        sys.exit(f"no footprints or symbols under {args.lib}")

    failures, warnings = check_footprints(args.klc, footprints, load_exceptions())
    report_warnings(warnings)
    failed = failures > 0
    failed |= check_symbols(args.klc, symbols, args.lib)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
