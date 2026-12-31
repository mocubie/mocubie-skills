"""Create a small runnable Mocubie package in a new directory."""

import argparse
import json
from pathlib import Path
import re
from string import Template


TEMPLATES = Path(__file__).resolve().parents[1] / "assets" / "templates"
RUNTIMES = {
    "python": ("main.py", ">=3.10 <3.14"),
    "nodejs": ("main.mjs", ">=22.15.0"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New package directory")
    parser.add_argument("--runtime", choices=RUNTIMES, required=True)
    parser.add_argument("--package-id", required=True, help="Stable reverse-domain ID")
    parser.add_argument("--app-id", default="clean")
    parser.add_argument("--name", default="Text cleanup", help="Package display name")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+", args.package_id):
        parser.error("Use a lowercase package ID such as org.example.text")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", args.app_id):
        parser.error("Use an ASCII letter followed by letters, digits or underscores")
    if not args.name.strip():
        parser.error("The package name cannot be blank")

    entry, version = RUNTIMES[args.runtime]
    manifest = Template((TEMPLATES / "manifest.yaml.in").read_text("utf-8")).substitute(
        package_id=args.package_id, app_id=json.dumps(args.app_id),
        name=json.dumps(args.name, ensure_ascii=False), runtime=args.runtime,
        entry=entry, version=version,
    )
    files = {"manifest.yaml": manifest.encode("utf-8")}
    for resource in (entry, "locales/en.yaml", "guide.md", "tests/request.json", "tests/expected.json"):
        files[resource] = (TEMPLATES / resource).read_bytes()
    files[".mocubieignore"] = (TEMPLATES / "ignore.txt").read_bytes()

    root = args.destination
    try:
        root.mkdir(parents=True)
    except FileExistsError:
        parser.error("Choose a new directory. Existing paths are never overwritten.")
    for name, content in files.items():
        target = root / name
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as handle:
            handle.write(content)
    print(f"Created {args.package_id}/{args.app_id} in {root}")


if __name__ == "__main__":
    main()
