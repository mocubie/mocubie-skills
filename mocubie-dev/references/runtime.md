# Runtime and events

## Choose the runtime

- For Python declare a range such as `">=3.10 <3.14"`. Mocubie uses uv to prepare a private environment. A root `requirements.txt` is discovered automatically unless the manifest declares explicit dependency groups.
- For Node.js use `">=22.15.0"` and an ES module entry (`.mjs`). Use a root `package.json` when npm modules are needed. Supply a matching `package-lock.json` for `npm ci`. Check lifecycle scripts before running them. Use real imports for dependency resolution. Do not inject `NODE_PATH` or assume that a source-tree `node_modules` will be used in managed mode.
- One package has one runtime. For an external executable use `programs` and `usesPrograms`. Resolve it from `ctx.programs` and pass an argument array without a shell.
- Put business-specific environment checks, model detection and service logic in the package. Use the host's field and event APIs for the interface.

For a Python package with optional libraries, list every group explicitly under the root.

```yaml
dependencies:
  base: { file: requirements.txt }
  charts:
    file: requirements-charts.txt
    name: "Chart rendering"
    optional: true
```

An entry that always imports the optional dependency declares `requires: [charts]`. If the feature is conditional, declare `requires: [{group: charts, when: {field: params.plot, equals: true}}]` and import the library only inside that branch. Use the same `exclusive` key on mutually exclusive builds. A GPU entry declares `resources: {gpu: true}` or `resources: {gpu: {field: params.device, in: [auto, cuda]}}`. Both group selection and GPU scheduling depend on static, non-secret values. Avoid provider-dependent conditions. Match the dependency and resource declarations to what the script actually uses.

GPU scheduling reserves capacity. Check which native runtime libraries each platform's wheels actually supply. Declare missing libraries in the same dependency group and load them in the worker before inference. Test a real GPU operation in a clean managed environment, check the active device or provider and exercise CPU fallback and explicit GPU failure separately.

## Entry points

Use `def main(ctx)` or `async def main(ctx)` in Python. In Node.js use `export function main(ctx)` or its async equivalent. The host supplies `ctx`. No SDK import or command-line parser is required. These implementations match the `inspect` example in [Manifest and interface](manifest.md).

```python
from pathlib import Path


def main(ctx):
    return {"length": Path(ctx.inputs["source"]).stat().st_size}
```

```js
import { stat } from "node:fs/promises";

export async function main(ctx) {
    const info = await stat(ctx.inputs.source);
    return { length: info.size };
}
```

Python uses dictionaries for `ctx.inputs`, `ctx.params`, `ctx.settings` and `ctx.programs`. In Node these are objects. Settings are limited to `usesSettings`. Host metadata includes `ctx.apiVersion`, `ctx.packageId`, `ctx.packageVersion`, `ctx.appId`, `ctx.commandId`, `ctx.locale` and `ctx.runId`. A helper can run before a run ID exists. A command has a command ID in place of an app ID. `ctx.sessionId` can be absent or null outside a GUI session.

| Directory | Use |
| --- | --- |
| `ctx.paths.package` | Read shipped resources. Changes invalidate the installed inventory. |
| `ctx.paths.temp` | Private scratch space for this invocation. It is removed afterwards. |
| `ctx.paths.data` | Persistent package data shared between runs of this copy. Coordinate concurrent writes. |

Write user artifacts to an explicit destination. Resolve output paths to existing absolute files or directories outside scratch before publishing. Recheck collisions when writing. Use a new file or a reviewed overwrite policy, particularly for retries.

## Event contract

`ctx` methods take positional arguments in both languages. Object payloads below use JSON notation.

| Call | Contract |
| --- | --- |
| `ctx.log(message, "info")` | A short diagnostic. Other levels are `debug`, `warning` and `error`. Do not print private inputs, request bodies, URLs with credentials or service replies. |
| `ctx.progress({"message":"Reading"})` | Supply a nonempty message. For known overall progress include both `value` and `total` on every update, with `0 <= value <= total` and `total > 0`. |
| `ctx.output("result", value)` | Replace a declared output. A returned output object can replace previously emitted values. |
| `ctx.append("result", part)` | Append a string fragment to a string or an array chunk to a table, array or multiple-value field. |
| `ctx.summary({"elapsed":230})` | Add scalar metrics. Declare `summary.elapsed: {label: "Time", format: durationMs}` for presentation. Use `bytes` for sizes, or a `unit` instead of a format. |
| `ctx.details({"id":"notes","title":"Notes","text":"..."})` | Append plain text to the current run's detail panel. Include needed line breaks. |
| `ctx.skip(message)` | Stop the current `main` call as skipped. The reason is an optional string. |
| `ctx.fail({"code":"invalid_source","message":"Cannot read source."})` | Fail the current item in a batch or the run otherwise. Use a stable code and a useful, localizable message. |

Return a mapping of declared output IDs to typed values. If the script already emitted every output, returning an empty object is sufficient. Keep long-running loops responsive to the boolean `ctx.cancelled`. Stop child processes and close or discard incomplete outputs on cancellation.

## Skipping a call

Make the [existing-result check](manifest.md#existing-results) in `main` before writes, model loading or billable requests. Check the full set of requested outputs and protect the original files. For example, when `expected` holds the required paths for this input, use the following check.

```python
if ctx.params["skipExisting"] and expected and all(path.is_file() for path in expected):
    ctx.skip(ctx.t("alreadyComplete"))
```

A skip stops that call immediately and waives required outputs. Do not catch the control signal. Helpers and lifecycle hooks cannot skip. After successful setup, teardown still runs. For a single invocation the final status is `skipped` with an optional top-level `message`. In a batch only the current item is skipped and the host continues. An all-skipped batch has status `success`.

## Overall progress

The desktop replaces the previous progress event. A message by itself clears the bar and the remaining-time estimate. Use it during preparation, such as model downloads, or while the total is unknown. Put transfer sizes in the message. Once work starts, keep the same task total across stages, including saving.

```python
ctx.progress({"message": "Downloading model · 12 / 73 MiB"})
ctx.progress({"message": "Recognizing", "value": 0, "total": 1, "format": "percent"})
ctx.progress({"message": "Recognizing", "value": 0.4, "total": 1, "format": "percent"})
# After publishing the output
ctx.progress({"message": "Saved", "value": 1, "total": 1, "format": "percent"})
```

Use `"format": "percent"` for a percentage alone. The desktop computes it from `value / total`. Omit the format for item counts. In a batch, report progress only within the current file. Mocubie converts the fraction into overall progress.

```js
ctx.progress({ message: "Rendering", value: pagesDone, total: pageCount });
```

## Batches

Follow the [batch declaration](manifest.md#batch-input). Write the single-file entry first. The host calls optional `setup(ctx)`, sequential `main(ctx)` calls and optional `teardown(ctx)` in one process. Only `main` is required. Python and Node hooks can be synchronous or asynchronous. Single runs also use these hooks with `ctx.batch` set to None or null. Helpers run separately.

```python
from pathlib import Path

def setup(ctx):
    if ctx.batch:
        files = ctx.batch.files
        indices = {Path(f).with_suffix("") for f in files if Path(f).suffix.lower() == ".idx"}
        ctx.batch.select([f for f in files if Path(f).suffix.lower() != ".sub"
                          or Path(f).with_suffix("") not in indices])
    return load_model(ctx.params)

def main(ctx):
    return {"text": ctx.state.read(ctx.inputs["source"])}

def teardown(ctx):
    ctx.state.close()
```

- In batch setup the designated input is absent. The optional `select` call accepts distinct original absolute paths once, allowing filtering, deduplication and reordering. The example keeps a SUB selected alone but avoids recognizing a matching IDX/SUB pair twice. Perform actual writes and service calls only inside `main`, after host retry checks. An empty selection runs no items.
- Each call gets fresh field values and shared `ctx.state`. During a batch use `ctx.batch.index` (zero-based), `total`, `root` (null for explicit files), `relativePath` and `stem`. A declared output directory parameter points to this item's parent. Create the directory and use the planned stem where appropriate. Protect existing files against unintentional replacement.
- Return a typed map per file or stream values with `ctx.output` and `ctx.append`. The host validates each successful call and stores `items[].outputs`, artifacts, status and retry keys. Numeric summary metrics add across files. Report local progress without building a file loop. Use `ctx.fail(error)` for item failures. Use `ctx.abort(error)` when a shared resource fails. The host applies the continue/stop policy.
- Only an ordinary app without a batch declaration may report internal steps through `ctx.item({id, status, ...})`. Finish each ID with `success`, `skipped` or `failed`. Do not supply retry keys or item outputs. Do not implement your own retry filter.
