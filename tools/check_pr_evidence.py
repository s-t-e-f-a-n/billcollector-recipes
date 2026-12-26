#!/usr/bin/env python3
"""Check the run-evidence binding on a PR (Tier 1).

A recipe contribution may claim that it was actually run on a live
BillCollector instance via two PR-body / commit-message trailers:

  Verified-At: <timestamp>            the claimed run time (free-form)
  Verified-Recipe-Sha256: <hex sha>   the recipe file bytes the run used

This check never re-runs the recipe - CI has no portal credentials, by
design. Evidence is attestation, not proof. The check only verifies the
*binding*: a claimed ``Verified-At`` must be bound to exactly the recipe
file bytes in the PR. The claimed sha is compared against the bytes of
every recipe file (``recipe-pw__*.yaml``) changed in the PR (``git diff
--name-only BASE..HEAD``), as they exist at the PR head (``git show
HEAD:<file>``).

Outcomes (written to ``GITHUB_OUTPUT`` as ``evidence=<value>``):

  verified    both trailers present and the sha matches at least one
              changed recipe file at the PR head (pass).
  unbound     ``Verified-At`` present without ``Verified-Recipe-Sha256``
              (pass, with a warning - the deprecation path for
              hand-written PRs).
  unverified  no ``Verified-At`` claim: recipe files changed without a
              claim, a docs-only PR that still carries a claim, or an
              orphan sha with no claim (pass).
  none        no run-evidence trailers and no recipe files changed (pass).
  mismatch    both trailers present but the sha matches no changed recipe
              file (exit 1).

Driven by the same environment as the version gate (``PR_BODY``,
``BASE_SHA``, ``HEAD_SHA``, ``GITHUB_OUTPUT``); run by the
``pr-evidence-gate`` workflow. Local runs work against any git repo:
``python tools/check_pr_evidence.py --repo <dir> --base-sha <b> --head-sha
<h>`` with ``PR_BODY`` set.
"""

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import check_pr_version  # noqa: E402

RECIPE_FILE_RE = re.compile(r"^recipe-pw__.*\.yaml$")


def _git(repo: pathlib.Path | None, *args: str) -> bytes:
    cmd = ["git"]
    if repo is not None:
        cmd += ["-C", str(repo)]
    cmd += list(args)
    return subprocess.check_output(cmd, stderr=subprocess.DEVNULL)


def _head_sha(repo: pathlib.Path | None, head_sha: str, path: str) -> str | None:
    """The sha256 of ``path``'s bytes at ``head_sha``; ``None`` when the
    file does not exist there (e.g. deleted in the PR)."""
    try:
        out = _git(repo, "show", f"{head_sha}:{path}")
    except subprocess.CalledProcessError:
        return None
    return hashlib.sha256(out).hexdigest()


def collect_changed(repo: pathlib.Path | None, base_sha: str,
                    head_sha: str) -> list[tuple[str, str | None]]:
    """The ``[(path, sha256-at-head)]`` pairs for the recipe files changed
    in ``base_sha..head_sha`` (non-recipe files are ignored)."""
    out = _git(repo, "diff", "--name-only",
               f"{base_sha}..{head_sha}").decode("utf-8")
    changed: list[tuple[str, str | None]] = []
    for line in out.splitlines():
        path = line.strip()
        if path and RECIPE_FILE_RE.match(path):
            changed.append((path, _head_sha(repo, head_sha, path)))
    return changed


def evaluate_evidence(trailers: dict, changed: list[tuple[str, str | None]]) -> dict:
    """The pure binding decision (unit-testable without git).

    ``trailers`` is the merged trailer map (lowercase keys) from the PR
    body and commit messages; ``changed`` is the
    :func:`collect_changed` result. Returns a dict with ``evidence`` (one
    of ``verified``, ``unbound``, ``unverified``, ``none``, ``mismatch``),
    ``ok`` (whether the check passes), a human-readable ``note``, and the
    ``changed`` / ``matched`` file lists.
    """
    has_at = "verified-at" in trailers
    claimed = (trailers.get("verified-recipe-sha256") or "").strip().lower()
    has_sha = bool(claimed)
    changed_paths = [p for p, _ in changed]
    matched = [p for p, h in changed if has_sha and h == claimed]

    def mk(evidence: str, ok: bool, note: str) -> dict:
        return {"evidence": evidence, "ok": ok, "note": note,
                "changed": changed_paths, "matched": matched}

    if has_at and has_sha:
        if changed:
            if matched:
                return mk("verified", True,
                          "Verified-Recipe-Sha256 matches: " + ", ".join(matched))
            return mk("mismatch", False,
                      "Verified-Recipe-Sha256 matches none of the changed "
                      "recipe files: " + ", ".join(changed_paths))
        return mk("unverified", True,
                  "Verified-At claim present but no recipe files changed "
                  "in the PR")
    if has_at:
        return mk("unbound", True,
                  "Verified-At present without Verified-Recipe-Sha256; the "
                  "claim is not bound to the PR's file bytes")
    if has_sha:
        return mk("unverified", True,
                  "Verified-Recipe-Sha256 present without a Verified-At "
                  "claim")
    if changed:
        return mk("unverified", True,
                  "Recipe files changed without a Verified-At claim")
    return mk("none", True,
              "No run-evidence trailers and no recipe files changed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=pathlib.Path, default=None,
                        help="the git repo to inspect (default: cwd)")
    parser.add_argument("--pr-body", default=None,
                        help="PR body text (default: $PR_BODY)")
    parser.add_argument("--base-sha", default=None,
                        help="PR base sha (default: $BASE_SHA)")
    parser.add_argument("--head-sha", default=None,
                        help="PR head sha (default: $HEAD_SHA)")
    args = parser.parse_args(argv)

    pr_body = (args.pr_body if args.pr_body is not None
               else os.environ.get("PR_BODY", ""))
    base_sha = args.base_sha or os.environ.get("BASE_SHA", "")
    head_sha = args.head_sha or os.environ.get("HEAD_SHA", "")
    commits = [_git(args.repo, "log", "--format=%B",
                    f"{base_sha}..{head_sha}").decode("utf-8")]

    trailers = check_pr_version.extract_trailer_map([pr_body, *commits])
    changed = collect_changed(args.repo, base_sha, head_sha)
    result = evaluate_evidence(trailers, changed)
    print(json.dumps(result, indent=2))

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"evidence={result['evidence']}\n")
            fh.write(f"result={json.dumps(result)}\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
