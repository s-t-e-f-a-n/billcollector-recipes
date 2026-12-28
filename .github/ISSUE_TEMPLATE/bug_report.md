---
name: Bug report
about: A recipe fails on the live portal, or the catalog is inconsistent
title: ''
labels: bug
assignees: ''
---

## What happened

A clear and concise description of what the bug is.

**Which is it?**
- [ ] A recipe fails on the live portal (steps below)
- [ ] The catalog is inconsistent (`index.json` vs. files, `sha256`
      mismatch, stale entry)
- [ ] CI or the evidence gates misbehave

## If a recipe fails on the portal

- **Recipe / service key:** <!-- e.g. `suewag` -->
- **`index.json` `version` (or `sha256`) of the recipe you ran:**
- **BillCollector version** (engine): <!-- release tag or commit -->
- **Where it fails:** <!-- step number / what the run view shows; redact
     first - no credentials, no personal account data, no document
     contents -->

## To reproduce

Steps to reproduce the behavior:
1. Go to '...'
2. Click on '...'
3. See error

**Note:** portals change over time - a previously working recipe may fail
after a portal redesign. If that is the case, say when you last verified
it, so the fix is an update, not a from-scratch rework.

## Expected behavior

A clear and concise description of what you expected to happen.

## Additional context

Add any other context about the problem here (redacted screenshots welcome).
