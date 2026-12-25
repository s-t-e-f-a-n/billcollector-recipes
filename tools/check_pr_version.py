#!/usr/bin/env python3
"""Check BillCollector-Version and Recipe-Schema trailers on a PR."""

import argparse
import json
import pathlib
import re
import sys

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?")
VERSION_TRAILER_RE = re.compile(r"(?im)^BillCollector-Version:\s*(\S+)")
SCHEMA_TRAILER_RE = re.compile(r"(?im)^Recipe-Schema:\s*(\d+)")


def parse_semver(raw: str | None) -> tuple[int, int, int] | None:
    if not raw:
        return None
    m = SEMVER_RE.match(raw.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def extract_trailers(texts: list[str]) -> tuple[str | None, int | None]:
    bc_version = None
    recipe_schema = None
    for text in texts:
        if not text:
            continue
        if bc_version is None:
            m = VERSION_TRAILER_RE.search(text)
            if m:
                bc_version = m.group(1).strip()
        if recipe_schema is None:
            m = SCHEMA_TRAILER_RE.search(text)
            if m:
                recipe_schema = int(m.group(1))
    return bc_version, recipe_schema


def evaluate(
    support: dict,
    bc_version: str | None,
    recipe_schema: int | None,
) -> dict:
    min_ver = str(support.get("min_contributing_version") or "").strip()
    supported_schemas = list(support.get("supported_schema_versions") or [1])
    reasons = []

    min_tuple = parse_semver(min_ver)
    cur_tuple = parse_semver(bc_version)
    if not bc_version:
        reasons.append(
            f"Missing `BillCollector-Version` trailer (minimum supported: `{min_ver}`)."
        )
    elif cur_tuple is None:
        reasons.append(
            f"Unparseable `BillCollector-Version: {bc_version}` (minimum supported: `{min_ver}`)."
        )
    elif min_tuple is not None and cur_tuple < min_tuple:
        reasons.append(
            f"`BillCollector-Version: {bc_version}` is below the minimum contributing version `{min_ver}`."
        )

    if recipe_schema is not None and recipe_schema not in supported_schemas:
        reasons.append(
            f"`Recipe-Schema: {recipe_schema}` is not in supported schemas {supported_schemas}."
        )

    return {
        "supported": len(reasons) == 0,
        "bc_version": bc_version,
        "recipe_schema": recipe_schema,
        "min_contributing_version": min_ver,
        "reasons": reasons,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--support",
        type=pathlib.Path,
        default=pathlib.Path("support.json"),
    )
    parser.add_argument("--pr-body", default="")
    parser.add_argument("--commit-message", action="append", default=[])
    args = parser.parse_args(argv)

    support = json.loads(args.support.read_text(encoding="utf-8"))
    bc_version, recipe_schema = extract_trailers([args.pr_body, *args.commit_message])
    result = evaluate(support, bc_version, recipe_schema)
    print(json.dumps(result))
    return 0 if result["supported"] else 1


if __name__ == "__main__":
    sys.exit(main())
