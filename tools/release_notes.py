#!/usr/bin/env python3
"""Release notes for a GitHub release, taken from CHANGELOG.md.

    python3 tools/release_notes.py VERSION [PREVIOUS]

Prints every CHANGELOG.md section newer than PREVIOUS, up to and including VERSION (so a
release that skips a few versions lists them all), joined into one list under "What's new",
with each version's own heading, then a link to the full changelog. PREVIOUS defaults to
the newest release tag before VERSION.

release.sh uses this for each new release. To fill in an existing release:

    python3 tools/release_notes.py 0.1.23 > notes.md
    gh release edit v0.1.23 --notes-file notes.md

Only Python's standard library is used.
"""

import os
import re
import subprocess
import sys

REPO = "fattykidd/jellyelec"
CHANGELOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "CHANGELOG.md")
HEADING = re.compile(r"^## (\d+(?:\.\d+)+)\s*$")


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def sections():
    """{version: its lines} for every "## 1.2.3" section of the changelog."""
    found = {}
    current = None
    with open(CHANGELOG, encoding="utf-8") as file:
        for line in file:
            match = HEADING.match(line)
            if match:
                current = match.group(1)
                found[current] = []
            elif line.startswith("## "):
                current = None  # a section that isn't a version, such as the early summary
            elif current:
                found[current].append(line.rstrip("\n"))
    return found


def previous_release(version):
    """The newest vX.Y.Z tag older than version, or None."""
    tags = subprocess.run(["git", "tag", "--list", "v*"], capture_output=True, text=True, check=False).stdout.split()
    older = [tag[1:] for tag in tags
             if re.fullmatch(r"v\d+(?:\.\d+)+", tag) and version_key(tag[1:]) < version_key(version)]
    return max(older, key=version_key) if older else None


def notes(version, previous):
    by_version = sections()
    if version not in by_version:
        sys.exit(f"CHANGELOG.md has no section for {version}.")
    included = sorted(
        (found for found in by_version
         if version_key(found) <= version_key(version)
         and (previous is None or version_key(found) > version_key(previous))),
        key=version_key, reverse=True,
    )
    lines = ["## What's new", ""]
    for found in included:
        if len(included) > 1:
            lines += [f"### {found}", ""]
        body = list(by_version[found])
        while body and not body[-1].strip():
            body.pop()
        lines += body + [""]
    if previous:
        lines.append(f"**Full changelog:** https://github.com/{REPO}/compare/v{previous}...v{version}")
    return "\n".join(lines).rstrip() + "\n"


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    version = sys.argv[1].lstrip("v")
    previous = sys.argv[2].lstrip("v") if len(sys.argv) == 3 else previous_release(version)
    sys.stdout.write(notes(version, previous))


if __name__ == "__main__":
    main()
