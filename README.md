# Mocubie skills

[`mocubie-dev`](mocubie-dev/SKILL.md) helps Codex build, diagnose and test app packages for [Mocubie](https://github.com/mocubie/mocubie). It targets Manifest format 1 and Host API 0.1.0. For automatic file batches and shared setup, check that `mocubie info --json` lists `batch` and `lifecycle`. Check for `skip` when using `ctx.skip()` on a single call. The skill includes focused references, runnable Python and Node.js starters, and a ZIP verification helper.

## Install

Clone [mocubie-skills](https://github.com/mocubie/mocubie-skills) or unpack a local copy. Copy the entire `mocubie-dev` directory to `$CODEX_HOME/skills/mocubie-dev` (by default `~/.codex/skills/mocubie-dev`). If a copy already exists, review local changes before updating. Restart Codex to pick up the skill.

The references and templates work offline. The helper scripts use Python 3.10+ with no third-party modules. To verify an app, make a compatible Mocubie executable available on PATH or supply its absolute path. A Python app needs uv and a suitable interpreter. A Node.js app needs a compatible Node.js version starting at 22.15.0. Prepare dependencies in advance for offline tests.

## Try it

> Use $mocubie-dev to turn my Python text formatter into a Mocubie package. Include a short user guide, test invalid input, and verify the ZIP with synthetic data in a fresh library.

For an editable example, run the following from a working directory outside the skill. Replace `<skill>` with the installed directory.

```sh
python "<skill>/scripts/create_package.py" text-tool --runtime nodejs --package-id org.example.text
python "<skill>/scripts/smoke_test.py" text-tool --app clean --request text-tool/tests/request.json --expect text-tool/tests/expected.json --zip-dir checked
```

The helper uses a disposable library and saves the verified ZIP in `checked`. The helper expects success by default. Use `--expect-skipped` to check a deliberate single skip. To verify a batch, pass `--expect-items FILE` with a JSON array of expected per-file outputs in execution order. Only test packages you trust. Their scripts and dependency installers run with your account's permissions.
