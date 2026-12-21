#!/usr/bin/env python3
"""Check the tracked files: no third-party file types, no home directory paths, no broken links in the docs,
and nothing outside nonfree/ that names a nonfree input or, in the build sources, the overlay itself."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = {
    ".7z", ".dwg", ".dxf", ".exe", ".f3d", ".gz", ".iges", ".igs", ".kicad_mod", ".kicad_pcb", ".kicad_sch",
    ".kicad_sym", ".otf", ".pcbdoc", ".pdf", ".schdoc", ".step", ".stl", ".stp", ".tar", ".ttc", ".ttf", ".woff",
    ".woff2", ".wrl", ".zip",
}
ALLOWED = re.compile(r"modules/[^/]+/base\.step")
HOME_PATH = re.compile(r"(?:/(?:Users|home)/|\\Users\\)\w[\w.-]*")
OVERLAY = "nonfree/"
# The free flavor is built from these, so they must work without the overlay; the two tools left out check it
FREE_SOURCES = re.compile(r"modules/.*|tools/(?!repo_check\.py$|mirror-issue\.sh$).*")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)|(?:href|src)=\"([^\"]+)\"")


def anchors(path):
    """The anchors GitHub gives the headings of a Markdown file."""
    text = re.sub(r"^```.*?^```", "", path.read_text(), flags=re.M | re.S)
    found = set()
    for heading in re.findall(r"^#+\s+(.+?)\s*$", text, re.M):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        name, n = slug, 0
        while name in found:
            n += 1
            name = f"{slug}-{n}"
        found.add(name)
    return found


def check_links(path):
    text = re.sub(r"^```.*?^```", "", path.read_text(), flags=re.M | re.S)
    for match in LINK.finditer(text):
        link = match[1] or match[2]
        if re.match(r"[a-z][a-z0-9+.-]*:", link, re.I):
            continue
        file, _, anchor = link.partition("#")
        target = (path.parent / file).resolve() if file else path
        if not target.exists():
            yield f"broken link {link}"
        elif anchor and target.suffix == ".md" and anchor not in anchors(target):
            yield f"no heading for link {link}"


def nonfree_inputs():
    """File names of the inputs in the overlay's lock file."""
    lock = ROOT / OVERLAY / "assets.lock"
    if not lock.exists():
        return set()
    entries = json.loads(lock.read_text())["entries"]
    return {Path(e["dest"]).name for e in entries} | {e["member"] for e in entries if "member" in e}


def main():
    inputs = nonfree_inputs()
    files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True)
    problems = []
    for name in filter(None, files.stdout.split("\0")):
        path = ROOT / name
        if not path.is_file():
            continue
        if path.suffix.lower() in FORBIDDEN and not ALLOWED.fullmatch(name):
            problems.append(f"{name}: file type not allowed, see Scope in CONTRIBUTING.md")
            continue
        for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if match := HOME_PATH.search(line):
                problems.append(f"{name}:{number}: home directory path {match[0]}")
            if name.startswith(OVERLAY):
                continue
            if found := sorted(i for i in inputs if i in line):
                problems.append(f"{name}:{number}: names the nonfree input {found[0]}; it belongs in {OVERLAY}")
            if FREE_SOURCES.fullmatch(name) and "nonfree" in line.lower():
                problems.append(f"{name}:{number}: the free build sources must not refer to the nonfree overlay")
        if path.suffix == ".md":
            problems += [f"{name}: {problem}" for problem in check_links(path)]
    if problems:
        sys.exit("\n".join(problems))
    print("repo check OK")


if __name__ == "__main__":
    main()
