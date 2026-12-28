# Accessibility

This repository is a data catalog: recipe files (`recipe-pw__*.yaml`),
`index.json`, and validation tooling. It has no user interface - the
catalog is consumed by the BillCollector app, which has its own
[accessibility statement](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/ACCESSIBILITY.md)
covering the web UI, the recipe catalog browser, and the known noVNC
limitations.

## Supported environments

- The catalog files are plain YAML and JSON - viewable in any text editor
  or in the browser at raw.githubusercontent.com.
- The in-app recipe catalog (install, update, the origin badge and the
  step-by-step summary before install) is part of the BillCollector UI.

## Known limitations

None specific to this repository - see the engine's statement for the UI
limitations that affect browsing and installing recipes.

## Reporting barriers

Please report accessibility barriers in the BillCollector UI (including the
recipe catalog views) in the engine repository: a bug report issue or the
Q&A discussion category.
