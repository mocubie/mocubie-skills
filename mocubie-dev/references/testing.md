# Testing and delivery

## Select the host and library

Use the user's chosen Mocubie executable or find `mocubie` on PATH. `mocubie info --json` reports the product version, `hostApi`, `manifest`, `desktop` and `capabilities`. Check the capabilities list for `batch` and `lifecycle` when using automatic batches or setup and teardown. Look for `skip` when skipping single calls. Use `mocubie --help` to confirm available commands when in doubt. On Windows a console build is convenient for scripts. A desktop build can also be invoked by a subprocess that waits for completion and captures stdout and stderr.

For manual tests, scope `MOCUBIE_HOME` to a fresh directory outside the package. Set the variable only in test subprocesses or follow this example in a dedicated PowerShell session.

```powershell
$lab = Join-Path ([IO.Path]::GetTempPath()) ("mcb-" + [guid]::NewGuid())
$env:MOCUBIE_HOME = Join-Path $lab "library"
$src = (Resolve-Path ./text-tool).Path
$app = "org.example.text/clean"
$case = Join-Path $src "tests/request.json"
```

Use synthetic inputs and outputs. An isolated library separates settings, registrations, history and logs. It does not prevent access to real files, installed tools, environment variables or the network. External dependency caches may be shared. With prepared dependencies, set `UV_OFFLINE=1`, `UV_PYTHON_DOWNLOADS=never` and `npm_config_offline=true` for offline installer checks. These settings do not restrict the app's own service calls.

## Development loop

The examples below use PowerShell variables from the preceding block.

```powershell
mocubie doctor --json
mocubie schema manifest
mocubie validate $src --strict --json
mocubie describe $app --dev $src --json
mocubie dev $src --status --json
```

`doctor` reports runtime availability and library locations. Only the selected runtime is needed. `schema` also accepts `app`, `definitions`, `settings`, `locale` and `options`. Static validation checks all declared languages and resources. Fix warnings before delivery. Inspect dependency files and package scripts before preparing or executing them.

```powershell
mocubie dev $src --managed --json
mocubie run $app --dev $src --request $case --dry-run --json
mocubie run $app --dev $src --request $case --jsonl
```

- `--dev DIR` explicitly selects the matching development copy. Always pass the full `package-id/app-id`. Without `--dev` these commands target the installed package.
- `--managed` prepares private dependencies. Use `dev DIR --update --json` after changing dependency declarations and `--rebuild` to replace a damaged managed environment. For a trusted checkout, `dev DIR --local --json` uses local dependencies. Return to managed mode before release checks.
- `--dry-run` skips the main entry but **can execute providers and validators**. It requires prepared dependencies. Do not combine it with `--prepare` or `--jsonl`. For an authorized first run, `run ... --prepare` can prepare missing groups.
- A request is a UTF-8 JSON object such as `{"inputs":{"text":"A"},"params":{"discardBlank":true}}`. Use `--request -` for stdin. Avoid mixing a request with individual field arguments. Pass absolute paths for fixtures. CLI relative paths use the caller's working directory.
- For a field with dynamic options, call `mocubie options $app FIELD --dev $src --request $case --json` using the actual field ID and relevant dependencies. Check that inactive fields disappear and restricted choices reject stale values.
- For [autocomplete](manifest.md#searchable-dropdowns-and-autocomplete), test a listed value and an unlisted string. With `allowCustom: true`, also test an empty suggestion list and a string violating a declared constraint.
- With a desktop build, `mocubie open $app --dev $src --request $case` opens a prefilled form. Inspect input validation, ordering, localization, field help, results and cancellation when relevant.

## Diagnose failures

Use `--json` for a single object, `--jsonl` for streamed run events ending in a `result` whose `value` contains the final result. Keep stderr separate. Capture the exit status before processing later commands.

For an app with [existing-result handling](manifest.md#existing-results), run the same input twice. Verify that the second call reports `skipped`, keeps existing files unchanged and avoids any repeated service requests. Test incomplete output sets and the disabled option. If the app declares `params.skipExisting`, check both `--skip-existing` and `--no-skip-existing`.

For automatic batches test both one file and multiple files, a folder with nested sources, same stems, mismatched extensions and one failing item. Check `items[].outputs` and the host counters. Verify one setup and teardown, filtering in setup, cancellation, skip/stop behavior and that retries cannot process newly added files. To test a retry, pass the original request to `run --request` with a top-level `retryItems` list of failed `retryKey` values. The entry never reads those keys.

For long-running apps inspect the streamed `progress` events for a single input and a batch. Check that model transfers emit only messages, known task progress stays visible across stage changes, and per-file counters and retries never reset the overall bar. Verify that a successful run reaches its total after the last output is saved and that an early stop preserves partial progress.

| Exit | Meaning and next step |
| --- | --- |
| 0 | Check for `success` or `skipped` and inspect the outputs, skip reason or individual batch rows. |
| 1 | Inspect the structured error and failing item. |
| 2 | Correct the request or declaration. Check field paths and typed values. |
| 3 | Check package availability, the selected copy, programs and dependency groups. |
| 4 | Partial success. Verify both retained outputs and failed units. |
| 130 | Cancellation. Check cleanup and incomplete artifacts before any retry. |

Use `history --limit 5 --json` and `logs RUN_ID --json` in the same library for completed runs. A validation failure before admission may have no run ID. Inspect `queue --json` for active runs. Use `cancel RUN_ID` only for a confirmed test run or a task the user explicitly wants stopped. Redact private paths and content when reporting a diagnosis.

## Verify the packaged result

1. Run `mocubie pack DIR --preview --json`. Check `included` and `excluded` against the required resources. Adjust the package-root `.mocubieignore` using gitignore-style rules. Remove secrets, samples, caches, test outputs and machine-specific files. The host excludes dependency directories and environment files. It rejects unsupported links.
2. Execute the [smoke helper](../scripts/smoke_test.py) with the local app key, a synthetic request, and optionally an expected JSON object matching a subset of `outputs`. The helper expects `success` by default. Pass `--expect-skipped` to verify an intentional single skip against an existing fixture. For a batch use `--expect-items FILE` with a JSON array such as `[{"length":3},{"length":12}]` to check the item count and an output subset per file in execution order. Use `[]` for a setup hook that selects zero files. Repeat `--group ID` for required optional groups. Its working directory and library are temporary. Use absolute paths inside requests to reach authorized fixtures. It discards raw diagnostics and app output after checking them. Reproduce failures with the manual commands above if details are needed.
3. Use `--zip-dir DIR` to retain the exact verified archive outside the source. Existing files are preserved. Without this option the helper removes its archive. For manual verification run `pack DIR --json` from a separate output directory, then `install ZIP`, `verify PACKAGE --json` and `run PACKAGE/APP --request FILE --json` in a fresh library without `--dev`.
4. Check failure cases relevant to the changes, e.g. missing inputs, denied access, interrupted services and mixed batches. For exported files inspect actual contents. Only report checks you ran. If credentials or a model are missing, distinguish mocked and real behavior.
