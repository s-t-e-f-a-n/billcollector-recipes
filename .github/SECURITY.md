# Security Policy

This repository is the recipe catalog for BillCollector: declarative
Playwright YAML files, no executable code and no credentials by contract.
A recipe runs **with the credentials of the installer's own vault item**
against the installer's own portal account - the security properties of a
recipe therefore directly affect whoever installs it. Security reports are
treated accordingly: please read this policy before reporting.

## Supported versions

Fixes are published on `main`. The BillCollector app reads `index.json`
from `main`, pins each recipe by `sha256`, and offers install/update from
the in-app catalog - after a fix is merged, update the recipe from the
catalog in the app (an update overwrites a local file only after your
confirmation).

## Reporting a vulnerability

**Do not open a public issue for a security problem.** Use one of these
private channels instead:

1. **Preferred: private vulnerability report.** On this repository's
   *Security* tab, choose *Report a vulnerability*. This creates a private
   advisory visible only to you and the maintainer.
2. **Alternative:** a private vulnerability report on the engine
   repository [BillCollector](https://github.com/s-t-e-f-a-n/BillCollector)
   - the catalog and the engine are maintained together.

What to include:

- Which recipe (service key, file, `index.json` entry) and which step.
- What the step does that it should not (e.g. sends data to a third party,
  triggers a state-changing action, leaks account data into a download).
- The `sha256` of the recipe file, or the `version` from `index.json`.

What never to include: real credentials, real account data, or real
documents. If you believe you have accidentally posted credentials in an
issue or comment, use GitHub's *Remove sensitive data* feature on that item
and **rotate the credential** - treat anything ever posted as compromised.

## What is in and out of scope

**In scope** - this repository:

- Recipe files (`recipe-pw__*.yaml`) that violate the closed method
  contract in a way that survives the engine's validation gate - i.e. a
  recipe that passes `validate_recipe` and still sends data out, performs
  destructive actions, or exfiltrates account data.
- The catalog tooling (`tools/`), `index.json` handling, and the CI
  evidence gates.

**Out of scope**:

- Behavior of the portals the recipes drive (report to the provider or to
  the engine repository if it is a daemon/engine issue).
- Vulnerabilities in BillCollector, Docker, Vaultwarden, or
  Chromium/Playwright - report those to the respective projects.
- Misuse: running a recipe against an account that is not your own is
  outside the project entirely (see the Legal section of the README).

## Response

- Reports are acknowledged as soon as possible, targeting a few working
  days.
- Investigation and the fix stay private until a correction is available.
  A malicious or defective recipe is removed or corrected, its `index.json`
  entry bumped, and the fix is described in a release note or discussion
  without re-disclosing the report's details; the reporter is credited
  (anonymously on request).
- The maintainer will never ask you for credentials, account access, or
  documents. If anyone claiming to act on this project asks for those, do
  not comply.
