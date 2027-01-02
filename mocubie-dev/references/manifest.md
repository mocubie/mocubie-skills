# Manifest and interface

Use UTF-8 YAML. The creation helper fills in the [starter template](../assets/templates/manifest.yaml.in). This smaller example shows the required metadata and a file inspection app.

```yaml
manifest: 1
hostApi: "^0.1.0"
id: org.example.inventory
name: "Inventory"
version: "0.1.0"
runtime: { type: python, version: ">=3.10 <3.14" }
apps:
  inspect:
    name: "Inspect file"
    entry: inspect_file.py
    inputs:
      source: { type: file, required: true, label: "Source file" }
    outputs:
      length: { type: integer, required: true, label: "Bytes" }
```

Use package-root-relative paths for resources, scripts and split files. A declaration such as `apps.inspect: { source: apps/inspect.yaml }` means that the referenced YAML contains the entry body starting with `name` and `entry`. The same pattern works for the whole `settings` or `definitions` block and static `options` lists. Keep each file inside the package. Cross-check the keys against the running host's schema when available.

## Batch input

Add `batch: {input: inputs.source}` next to `entry` in the example above to accept a single file, ordered files or a folder. For exports, optionally include `outputDir: params.destination` in that mapping and declare `params.destination` as a single `directory` with `mode: save`. It remains an ordinary save directory on single runs.

- The one designated field must be a required non-null single `file` under `inputs`. Do not declare `multiple`, a file/directory union, conditional visibility, providers, choices or save mode there. Keep other inputs fixed. Use `multiple: true` or a directory without a batch declaration for joint operations like merging.
- Remove legacy boolean batch flags, retry declarations, custom scanning and duplicate controls. The host supplies `fileFilter`, `recursive` (folder only) and `onError`. Omit their definitions and locale entries. Use `when: {field: inputs.source, kind: batch}` for batch-only settings. Use `kind: file` for a single-file provider. Helpers receive submitted paths before scanning.
- Declare outputs per invocation, including optional keys and multiple-file results where needed. Follow [runtime and events](runtime.md#batches) for lifecycle, output planning, errors and retries.

## Existing results

An app can declare an ordinary parameter to skip completed work, with or without `batch`. For example, add this field under the app's `params` and localize the label and description.

```yaml
skipExisting:
  type: boolean
  label: Skip existing results
  description: Skip a recording when all requested formats already exist. Turn off to save a new copy.
  default: true
  remember: false
```

Set the default, persistence and visibility to suit the app. Without a `when` condition the field is available for single and batch calls. Explain what happens when the user disables skipping. [Apply the policy in main](runtime.md#skipping-a-call).

## Fields

- `inputs` holds per-run inputs such as files, text and destinations. `params` holds reusable choices and is eligible for GUI presets. Set `remember: false` on a parameter that should not persist. `outputs` declares the result contract. The host builds the form from these maps.
- The default app layout (`formLayout: split`) places inputs and save destinations on the right and other parameters on the left. For a large results table or long text results, set `formLayout: sidebar` beside `entry` in the app declaration to move all fields to the left. Keep the same `inputs` and `params` maps so request and preset behavior stays the same. Commands do not accept `formLayout`.
- Use stable identifiers matching `[A-Za-z][A-Za-z0-9_]*`. Input and parameter IDs must be distinct within an entry. Scope references as `inputs.source`, `params.format` or `settings.endpoint`. Quote strings that look like YAML scalars.
- Use scalar types `string`, `integer`, `number`, `boolean` and `url`. Use `multiple: true` for a list of one type, `items` on an `array`, `properties` on an `object` and `columns` on a `table`. Use `json` for arbitrary JSON. Keep defaults and constraints consistent with the type. A missing optional field and an explicitly nullable value can require different handling.
- Use `file`, `directory` or `type: [file, directory]` for paths. A single new destination uses `mode: save` on `file` or `directory`. Confirm that the parent exists and protect existing files. Extensions omit the dot. Group filter choices with `filters: [{id: images, name: Images, extensions: [png, jpg]}]`.
- Table columns reject `multiple: true`, even through a `ref`. Return one row/column per file or use a standalone file output with `multiple: true`.
- Use `clickAction` on top-level outputs and output table columns of type `file`, `directory` or `[file, directory]`. For a standalone list, it applies to each item. Omit it for the default `reveal` behavior, which selects the item in the file manager and opens drive roots directly. Set `clickAction: open` to open files with the system default app and folders in the file manager. Right-clicking a link offers open, reveal and copy full path. Return an existing absolute path outside the run's temporary storage.
- A shared declaration belongs in `definitions`. Reference it with `{ref: quality, label: "Image quality"}`. Local attributes replace inherited attributes. Define `type` in the original definition. Avoid chains of references.

For example, place these fields under an entry's `params`.

```yaml
format:
  type: string
  default: csv
  options:
    - { id: comma, value: csv, label: "CSV" }
    - { id: plain, value: txt, label: "Text" }
precision:
  type: integer
  default: 2
  when: { field: params.format, equals: csv }
  options:
    - { id: whole, value: 0 }
    - { id: cents, value: 2, label: "Two places" }
```

Every static option has a unique `id` and a unique typed `value`. Omitting `label` displays the value as text. A conditional field is absent while inactive. Omit it from CLI requests and guard access in code. Conditions support `all`, `any`, `not` and field predicates such as `equals`, `in`, `exists`, `kind` and `anyExtension`. Avoid dependency cycles.

### Searchable dropdowns and autocomplete

Check for `autocomplete` in the `capabilities` list from `mocubie info --json` before using these attributes. Place them beside `options` on the field.

- For ordinary dropdowns, search appears by default for multiple selections and for single selections with more than six choices. Set `searchable: true` or `false` to override this. Omit `searchable` with `radio` or `autocomplete`.
- Use `control: autocomplete` for a single `string` with options. The desktop filters the loaded suggestions by label or value. Selecting a suggestion submits the `value`. Pass that same value in CLI requests.
- Only autocomplete fields accept `allowCustom`. It defaults to `false`. Set it to `true` to accept unlisted strings, even with no suggestions. Keep length and pattern checks. Do not combine custom values with `hideIfSingle: true`.

For example, declare these fields under `params` to suggest model IDs for the selected service.

```yaml
service:
  type: string
  searchable: true
  default: local
  options:
    - { id: local, value: local, label: Local }
    - { id: hosted, value: hosted, label: Hosted }
model:
  type: string
  control: autocomplete
  allowCustom: true
  required: true
  minLength: 1
  options: { provider: src/list_models.py, dependsOn: [params.service] }
```

The provider receives `params.service`. Typing in `model` filters results locally. For custom values, submission skips the provider unless `autoSelect: first` must supply a missing value. Use `mocubie options` to test the provider explicitly. Use static options (inline or from `source`) in `settings.fields`.

## Dynamic fields and validation

```yaml
track:
  type: integer
  options:
    provider: tracks.py
    dependsOn: [inputs.source]
    autoSelect: first
    hideIfSingle: true
end:
  type: number
  min: 0
  derive: { provider: duration.py, dependsOn: [inputs.source] }
```

Each helper exports `main(ctx)`. Providers see only declared field dependencies among inputs, params and settings. Avoid side effects and expensive work on every edit. The host may query more than once. Helpers may log and return their data. They cannot publish app events.

- Options providers return an array of `{value, label}` records, e.g. `[{"value": 0, "label": "Main"}]`. Localize labels in the provider. Use automatic selection and hiding only for a single-choice field.
- A derive provider returns an object with any relevant subset of `visible`, `default`, `min` and `max`. Bounds can tighten the declared range.
- For cross-field checks declare `validate: validate.py` on the entry. Return `[]` for success or a list such as `[{"field": "inputs.source", "code": "invalid", "message": "Choose a readable file."}]`. Use localized messages when offered by the package.

## Settings, commands and tools

```yaml
settings:
  fields:
    apiKey: { type: string, secret: true }
    probePath: { type: file, label: Analyzer executable }
  commands:
    inspect:
      name: "Check configuration"
      entry: check.py
      usesSettings: [probePath]
      usesPrograms: [probe]
      outputs:
        status: { type: string }
programs:
  probe: { setting: probePath, label: Media analyzer }
```

Use the executable name as the stable program ID. Give the program a nonblank `label` when the display name differs from the ID. **External programs** uses the translated label, then the manifest label, then the ID. The associated file setting has its own label. Include its ID in `usesSettings` to honor the user's path override.

Declare `usesSettings: [apiKey]` only on entries that need the key. Secrets are single strings without defaults, constants or options. Do not reference a secret from a condition or provider dependency. For maintenance actions such as downloading assets use settings commands. A command can declare `confirm: true`. Use `usesPrograms` to receive resolved paths in `ctx.programs`. `siblingOf` references another program ID and `optional: true` permits absence. Check availability before invocation.

## Localization and help

Set `defaultLocale: en` and register one entry file per language under `locales`, e.g. `{en: locales/en.yaml, en-GB: locales/en-GB.yaml}`. Keep default display strings in the declarations. The default locale file holds only `messages` for scripts. Omit that file when there are no script messages. Translate the same logical paths even if the declarations are split across files. For external programs, translate only a declared `programs.<id>.label`. Keep executable IDs and lookup settings unchanged. Omit translations for names shared across languages.

```yaml
programs:
  probe: { label: Media analyser }
apps:
  inspect:
    name: "Analyse file"
    params:
      precision:
        options: { whole: "Whole number", cents: "Two decimal places" }
messages:
  counted: "{count} records"
```

Include `messages: {counted: "{count} items"}` in the default file for that example. Map option IDs directly to translated strings and filter IDs to `{name: "..."}`. Neither a numeric value nor an array index identifies a translated option. Keep placeholder names identical across languages. Call `ctx.t("counted", count=n)` in Python or `ctx.t("counted", {count: n})` in Node.js. Interpolation accepts strings and finite numbers. Double literal braces.

### Split language files

Check `mocubie schema locale` on the target host. Older hosts can share the same Manifest and Host API versions but require inline translations. Keep the `locales` paths in `manifest.yaml` unchanged. On a host supporting `source`, the example above can use this `locales/en-GB.yaml`.

```yaml
programs:
  probe: { label: Media analyser }
apps:
  inspect: { source: locales/en-GB/apps/inspect.yaml }
messages:
  - { source: locales/en-GB/messages/inspect.yaml }
```

Move the body of `apps.inspect` to `locales/en-GB/apps/inspect.yaml`. Start directly with the translated attributes.

```yaml
name: "Analyse file"
params:
  precision:
    options: { whole: "Whole number", cents: "Two decimal places" }
```

- Split each `apps.<id>` independently. Other apps can stay inline. The whole `settings` or `definitions` section can also use a single reference, e.g. `settings: {source: locales/en-GB/settings.yaml}`. Resolve every path from the package root. A reference contains only `source` and cannot forward to another reference.
- In any language, including the default, use either an inline `messages` map or a nonempty list of references. Each file contains a flat map, so `locales/en-GB/messages/inspect.yaml` contains only `counted: "{count} records"` in this example. Keep IDs unique across files in one language. A map such as `messages: {source: Text}` defines the literal message ID `source`.
- Preserve `ctx.t` calls, placeholders and fallback behavior. Run `mocubie validate DIR --strict --json` and check that `mocubie pack DIR --preview --json` includes every referenced file.

### Markdown help

Declare Markdown help once per language under the same document ID.

```yaml
docs:
  - { id: guide, locale: en, title: "Guide", path: guide.md }
  - { id: guide, locale: en-GB, title: "Guide", path: guide.en-GB.md }
```

Add `help: {doc: guide, anchor: select-source}` to the app or field and a heading such as `## Choose a source {#select-source}` to every translation. The same anchor must identify the same topic in each file. A missing chapter can produce a warning. Check warnings as well as validation success.
