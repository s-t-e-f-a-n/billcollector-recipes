# Contributing to the BillCollector Recipes catalog

Recipes are the highest-impact contribution to BillCollector: a verified
recipe is usable by every user of a portal, with no code on the user's
side. Thank you for your interest.

## How contributions work

The full contribution flow is documented in the
[README](README.md#contribution-flow) - in short:

1. **New provider?** Open an issue first - the maintainer can help with a
   capture (a manual session trains a recipe proposal directly).
2. Fork, add `recipe-pw__<service>.yaml` (or change an existing one), and
   update the `index.json` entry (fields: `service`, `name`,
   `description`, `sha256` of the file bytes, `version` bumped on change,
   `origin`, `updated`, `source`).
3. Open a PR against `main` - the [PR template](.github/PULL_REQUEST_TEMPLATE.md)
   walks through the required proof.

## Writing recipes

The engine documentation is the single source of truth:

- [Recipe methods](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/doc/RECIPE_METHODS.md)
  - the closed safety surface: deny-by-default method allowlist, `press`
  sends only `Enter`/`Tab`, no control words in locator targets,
  `pdf`/`csv`/`xlsx`/`zip` downloads only.
- [Recipe authoring](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/doc/RECIPE_AUTHORING.md)
  - authoring, training from a manual session, testing, and the
  Contribute / Push publish paths (one-click PR with write access, or
  copy-paste without).
- [The recipe schema](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/apps/recipes_playwright/recipe-pw-schema.yaml)

## Proof: CI green + run evidence

CI validates every recipe against the engine's full gate (schema + the
goto-first, login, variable, method, safety and notice contracts) - the
same gate the app runs at install time. But a recipe is worth trusting
because it was actually run on a live BillCollector instance, not because
it parses: the PR must carry the file-bound run evidence
(`Verified-At` + `Verified-Recipe-Sha256`, bound by the `pr-evidence-gate`
check to a recipe file changed in the PR). See [Run
evidence](README.md#run-evidence) in the README. The in-app
**Contribute → Push** flow writes both trailers for you from the verified
run.

## Rules

- **Naming** per the [Naming](README.md#naming) section of the README:
  service key lowercase with underscores, filename
  `recipe-pw__<service>.yaml`, `serviceName` equal to the service key,
  `name` in `index.json` the provider's full official name.
- **`sha256` over the file bytes**, `version` bumped and `updated` set on
  every change to a recipe.
- **No credentials, no personal data** in recipes, `index.json` entries,
  PRs, or screenshots. A recipe names its vault item (`<service> <user>`)
  - it never carries a value.
- **No new network exposure**: a recipe that sends data to a third party
  or performs a state-changing action beyond the portal's normal
  document flow is a contract change - raise it in an issue on
  [BillCollector](https://github.com/s-t-e-f-a-n/BillCollector) first.
- **AI-assisted recipes are welcome.** Declare them in the PR. You remain
  responsible: the recipe must pass the engine's gate and a live run, and
  you warrant that you have the right to contribute it (see
  [Legal](README.md#legal)).
- **One focused change per PR** - one recipe, or one recipe plus its
  `index.json` entry.

## Legal

This repository collects documents from **your own** accounts via **your
own** automation. Whether automating a portal is allowed depends on that
portal's terms of service; the risk sits with you as the one running the
automation. This is the documented project position, not legal advice.
Contributors warrant that they have the right to contribute their recipe.
