# BillCollector Recipes

The official recipe catalog for
[BillCollector](https://github.com/s-t-e-f-a-n/BillCollector) — a
self-hosted daemon that downloads documents (invoices, statements) from
personal web portals on a schedule, with your own credentials, stored in
your own Vaultwarden vault.

Recipes are **declarative Playwright YAML files**: a list of steps (goto,
click, type, download, ...) that the engine executes against your own
portal account. They contain no executable code and no credentials — the
engine validates every recipe against a closed JSON schema before it can
be installed, and again before every run.

## How this repository works

- `index.json` is the single catalog source. Each entry carries the
  `service` key, a display `name`, a `description`, the `sha256` of the
  recipe file (so the app can detect updates without extra fetches), a
  `version`, the `origin` (`community` or `maintainer`), the `updated`
  date, and a `source` link (the PR or file the recipe came from). Three
  keys are optional and validated only when present: `country` (the ISO
  3166-1 alpha-2 code of the country the service operates in),
  `verified_at` (the date of the last verified run, `YYYY-MM-DD`), and
  `verified_by` (`community` or `maintainer`).
- The layout is flat, using the exact filename convention the engine uses
  internally: `recipe-pw__<service>.yaml` (service key lowercased, spaces
  become underscores). A file here is drop-in installable — that is why
  `index.json` carries no `file` field.
- The BillCollector app reads `index.json` from `main`, pins each file by
  `sha256`, and offers install/update from its in-app recipe catalog. An
  install always passes the engine's full validation gate (JSON schema +
  C3 method surface + goto-first), which is the **authoritative** gate —
  the CI in this repository is contributor convenience.

## Contribution flow

1. New provider? Open an issue first — the maintainer can help with a
   capture — then fork and add or fix a recipe.
2. Open a pull request against `main`.
3. The maintainer reviews: CI green + file-bound run evidence (see
   [Run evidence](#run-evidence)), or — when the PR carries none — a
   spot-checked install of the recipe against a development build.
4. The PR is merged — you keep your credit on `main`.

## Run evidence

A recipe is worth trusting because it was actually run on a live
BillCollector instance, not because it parses. The contributor attests to
that in the PR; CI never re-runs the recipe (it has no portal credentials,
by design), so the evidence is **attestation, not proof**.

Two trailers in the PR body (or a commit message) make the attestation:

    Verified-At: 2026-12-25 10:00:00
    Verified-Recipe-Sha256: <sha256 of the recipe file bytes the run used>

The in-app **Contribute → Push** flow writes both trailers for you from the
verified run, so most PRs never need them by hand. For hand-written PRs, add
the two lines to the PR description.

The `pr-evidence-gate` check binds the claim to the PR's file bytes: the
`Verified-Recipe-Sha256` must match at least one `recipe-pw__*.yaml` file
changed in the PR (as it exists at the PR head). It reports one of five
outcomes:

| outcome      | meaning                                                                                          | result          |
|--------------|--------------------------------------------------------------------------------------------------|-----------------|
| `verified`   | both trailers, and the sha matches a changed recipe file                                         | pass            |
| `unbound`    | `Verified-At` present without `Verified-Recipe-Sha256`                                           | pass + warning  |
| `unverified` | no `Verified-At` claim: recipe changed without one, a docs-only PR that carries one, or an orphan sha | pass            |
| `none`       | no run-evidence trailers and no recipe files changed                                             | pass            |
| `mismatch`   | both trailers, but the sha matches no changed recipe file                                        | **fail**        |

**Merge rule.** A recipe PR merges when CI is green **and** it carries
`verified` evidence. PRs with `unverified`, `unbound`, or `none` (no
file-bound run evidence) still merge, but the maintainer spot-checks an
install of the recipe against a development build first. `mismatch` blocks
the merge until the claim is corrected or removed.

## Naming

- **service key**: lowercase, spaces replaced by underscores
  (e.g. `my_utility`).
- **file**: `recipe-pw__<service>.yaml` — the key derived exactly as the
  engine does it (`config.recipe_filename_for` in the engine repo).
- The YAML's `serviceName` must equal the service key.
- The `name` in `index.json` is the provider's full official name
  (e.g. "Baltimore Gas & Electric"), not an abbreviation or all-caps
  acronym — it is what users see in the app's recipe catalog.
- `index.json` lists every recipe file and vice versa; the `sha256` is
  computed over the file bytes. Bump `version` and set `updated` on
  every change to a recipe.

## Why some recipes are not here (the keep-builtin rule)

Only the recipes for the engine's own mock portal (`test*`) stay built-in
in the engine repository: the regression suite and the onboarding check
run against the mock, and the mock is ours and never changes. Every
real-portal recipe belongs in this repository — no real portal can be
certified "will never change".

## Writing recipes

The engine documentation is the single source of truth:

- [Recipe methods](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/doc/RECIPE_METHODS.md)
- [Recipe authoring](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/doc/RECIPE_AUTHORING.md)
- [The recipe schema](https://github.com/s-t-e-f-a-n/BillCollector/blob/main/apps/recipes_playwright/recipe-pw-schema.yaml)
- The in-app **trainer** turns a manual session capture into a validated
  recipe proposal you review in the recipe editor — see the "Training:
  from a session to a recipe" section of the
  [engine README](https://github.com/s-t-e-f-a-n/BillCollector#training-from-a-session-to-a-recipe).

## Security

- Recipes are declarative YAML validated against a closed schema — there
  is no code-execution surface in the contract.
- A recipe runs **with the credentials of the task's vault item** (named
  `<service> <user>`, exact match). Read a community recipe before you
  install it: the app shows the origin badge and a step-by-step summary
  in the recipe's detail view before any install, and an update overwrites
  a local file only after your confirmation.

## Legal

This repository collects documents from **your own** accounts via **your
own** automation. Whether automating a portal is allowed depends on that
portal's terms of service; the risk sits with you as the one running the
automation. This is the documented project position, not legal advice.
Contributors warrant that they have the right to contribute their recipe.

## License

MIT — see [LICENSE](LICENSE).
