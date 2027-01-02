---
name: mocubie-dev
description: Create, extend, debug, review and verify Python or Node.js app packages for Mocubie. Use for Mocubie package manifests, script adapters, forms, localization, help, dependency errors and ZIP testing. Excludes ordinary use of installed apps and development of the desktop host.
---

# Mocubie package development

Target Manifest format `1` and Host API `0.1.0`. Use `hostApi: "^0.1.0"` and package version `0.1.0` for a new package unless the user specifies another supported target. Package versions, Manifest format and Host API are independent. Preserve existing IDs and versions when editing unless the task calls for a change.

## Choose the smallest useful workflow

- **Start a package.** Identify the requested inputs, outputs, side effects and runtime. Group related apps that can share a runtime and settings. Use a publisher-owned reverse-domain ID, or a provisional ID such as `org.example.text` if ownership is unknown. Use `mocubie init DIR --id ID --runtime python` (or `nodejs`) for a bare skeleton. For a runnable example with form, messages, help, tests and packaging exclusions, use the starter below.
- **Wrap a script or executable.** Preserve the working business logic. Move command-line parsing behind a separate entry point, map typed values from `ctx` and expose actual results. Declare external binaries under `programs` by executable ID. Use `label` for the display name and pass arguments separately. Check defaults and overwrite behavior with synthetic files.
- **Edit or diagnose.** Inspect the package root, split declarations, entry scripts and existing tests first. Reproduce the specific failure in an isolated library before changing a working setting or rebuilding dependencies. Check the same case afterwards.
- **Choose a field control.** Use [searchable dropdowns and autocomplete](references/manifest.md#searchable-dropdowns-and-autocomplete) for lists users need to filter. Enable custom values only when the script can handle unlisted strings.
- **Organize translations.** Keep small locales inline. For large or multi-app packages, consider [splitting language files](references/manifest.md#split-language-files) by app, shared section or script messages. Check the target host's locale schema before introducing references.
- **Process independent files.** Declare one scalar file and `batch: {input: inputs.source}`. Write one `main(ctx)` per file and let the host enumerate and retry. See [batch fields](references/manifest.md#batch-input) and [setup, selection and teardown](references/runtime.md#batches). Leave batch off for a single operation that needs the entire selection.
- **Handle existing results.** If the app offers skipping, declare `params.skipExisting` and its translations. Check completeness in `main` for both single and batch calls. Use [`ctx.skip(message)`](references/runtime.md#skipping-a-call) before sending requests or writing new files.
- **Review only.** Report concrete defects with file locations, consequences and reproduction steps. For an untrusted package, limit checks to source and archive inspection plus static validation.

Read only the references needed for the task.

| Task | Reference |
| --- | --- |
| Forms, shared fields, settings, external programs, providers, locale files, Markdown anchors | [Manifest and interface](references/manifest.md) |
| Python and Node.js entry points, GPU dependencies, outputs, [overall progress](references/runtime.md#overall-progress), batches, cancellation | [Runtime and events](references/runtime.md) |
| CLI capability checks, development copies, debugging, packaging and verification | [Testing and delivery](references/testing.md) |

## Runnable starter

Resolve `scripts/` and `assets/` relative to this skill's directory. Run commands from the user's working directory, substituting absolute helper paths. Both helpers use Python 3.10+ and its standard library. Choose `nodejs` to generate an ES module instead of Python.

```sh
python "<skill>/scripts/create_package.py" text-tool --package-id org.example.text --runtime python
python "<skill>/scripts/smoke_test.py" text-tool --app clean --request text-tool/tests/request.json --expect text-tool/tests/expected.json
```

For an intentional single skip use `--expect-skipped`. For batch runs use `--expect-items FILE` with a JSON array of expected per-file output objects in execution order. Pass `--cli PATH` if `mocubie` is outside PATH. The first command requires a new destination. The second packs, installs, verifies and runs the app in a disposable library. It requires a trusted package and a compatible local host. Use `--zip-dir DIR` if the user needs the tested archive. Adapt the app key, implementation, guide, test request and assertions together before delivery. Remove starter behavior unrelated to the user's task.

## Verification boundaries

Use a fresh `MOCUBIE_HOME` for manual work and a private output directory for test artifacts. Package code, helpers and installers run with the current user's OS permissions. Review source and dependency installers before executing them. Use mock services and synthetic inputs unless real calls, charges or edits to user data are authorized.

Check the relevant failure cases as well as the successful output. For delivery, inspect the pack preview and repeat the critical behavior from the installed ZIP under managed dependencies. Summarize exactly what passed and what remains untested. If the host is unavailable, perform the independent checks you can and identify the missing host verification.
