"""Pack, install and run a trusted app in a temporary Mocubie library."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path.name}")
    return value


def check_outputs(outputs, expected, scope):
    for key, value in expected.items():
        # Python compares True == 1. Compare typed JSON values including nested data.
        if key not in outputs or json.dumps(outputs[key], sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"Output mismatch for {scope}.{key}")


def exercise(args, work):
    # Keep this process and the user's library unchanged. The app and any
    # installers still run with the caller's OS permissions.
    env = dict(os.environ, MOCUBIE_HOME=str(work / "home"))

    def cli(command, *words):
        proc = subprocess.run(
            [args.cli, command, *words, "--json"], env=env, cwd=work,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=args.timeout,
        )
        if proc.returncode:
            # Diagnostics may contain paths, service responses or private text.
            raise ValueError(
                f"{command} exited with {proc.returncode}. "
                "Reproduce that step in a private test library to inspect diagnostics."
            )
        return json.loads(proc.stdout)

    info = cli("validate", args.source)
    if not info["valid"] or info["warnings"]:
        raise ValueError("Resolve validation errors and warnings before testing.")
    package = info["packageId"]
    app = f"{package}/{args.app}"
    preview = cli("pack", args.source, "--preview")
    packed = cli("pack", args.source)
    archive = Path(packed["path"]).resolve(strict=True)
    if archive.parent != work or archive.name != f"{package}-{info['version']}.zip":
        raise ValueError("Unexpected package path or version")
    with ZipFile(archive) as bundle:
        files = [item["path"] for item in preview["included"]]
        if sorted(bundle.namelist()) != sorted(files) or bundle.testzip() is not None:
            raise ValueError("The ZIP failed inspection. Check the pack preview.")
    flags = [part for group in args.group for part in ("--group", group)]
    cli("install", archive, *flags)
    check = cli("verify", package)
    if not check["valid"] or check["sha256"] != packed["sha256"]:
        raise ValueError("The installed inventory does not match the archive.")
    cli("describe", app)
    result = cli("run", app, "--request", args.request)
    expected_status = "skipped" if args.expect_skipped else "success"
    if result["status"] != expected_status or result["appId"] != app:
        raise ValueError(f"Expected a result for the selected app with status {expected_status}.")
    check_outputs(result["outputs"], args.expected, "outputs")
    checks = len(args.expected)
    if args.expected_items is not None:
        items = result.get("items", [])
        if result.get("summary", {}).get("total") != len(items):
            raise ValueError("Expected a batch result with a matching item count")
        if len(items) != len(args.expected_items):
            raise ValueError(f"Expected {len(args.expected_items)} items, got {len(items)}")
        for i, (item, expected) in enumerate(zip(items, args.expected_items)):
            if "outputs" not in item:
                raise ValueError(f"Missing item outputs at index {i}")
            check_outputs(item["outputs"], expected, f"items[{i}].outputs")
            checks += len(expected)
    if args.zip_dir:
        target = args.zip_dir / archive.name
        args.zip_dir.mkdir(parents=True, exist_ok=True)
        with archive.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        print(f"Saved {target}")
    print(f"Verified {app} {info['version']} ({len(files)} files, "
          f"{checks} output checks). ZIP SHA-256 {packed['sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Trusted package source directory")
    parser.add_argument("--cli", default="mocubie", help="Mocubie executable or PATH name")
    parser.add_argument("--app", required=True, help="App key inside the manifest")
    parser.add_argument("--request", type=Path, required=True, help="Synthetic JSON request")
    parser.add_argument("--expect", type=Path, help="Expected subset of the outputs object")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--expect-skipped", action="store_true", help="Expect a single run with status skipped")
    mode.add_argument("--expect-items", type=Path, help="JSON array of expected output subsets in batch order")
    parser.add_argument("--group", action="append", default=[], help="Install an optional group")
    parser.add_argument("--zip-dir", type=Path, help="Save the verified ZIP without replacing files")
    parser.add_argument("--timeout", type=int, default=180, help="Seconds per CLI step")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", args.app) or args.timeout < 1:
        parser.error("Use a valid app key and a positive timeout")
    executable = shutil.which(args.cli)
    if not executable:
        parser.error("Mocubie was not found. Supply --cli with an executable path.")
    args.cli = Path(executable).resolve(strict=True)
    args.source = args.source.resolve(strict=True)
    args.request = args.request.resolve(strict=True)
    read_object(args.request)
    args.expected = read_object(args.expect) if args.expect else {}
    if args.expect and not args.expected:
        parser.error("--expect needs at least one output to check")
    args.expected_items = None
    if args.expect_items:
        args.expected_items = json.loads(args.expect_items.read_text(encoding="utf-8"))
        if not isinstance(args.expected_items, list) or not all(
            isinstance(item, dict) for item in args.expected_items
        ):
            parser.error("--expect-items needs an array of output objects")
    if args.zip_dir and args.zip_dir.resolve().is_relative_to(args.source):
        parser.error("Save ZIPs outside the package source.")
    if Path(tempfile.gettempdir()).resolve().is_relative_to(args.source):
        parser.error("Select a system temporary directory outside the package source.")
    with tempfile.TemporaryDirectory(prefix="mcb-") as directory:
        exercise(args, Path(directory).resolve())


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error)) from error
