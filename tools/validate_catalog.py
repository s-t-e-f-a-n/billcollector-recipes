#!/usr/bin/env python3
"""Validate the BillCollector recipes catalog.

Run by CI (the engine is shallow-cloned from the mirror main and its
``apps/`` dir put on PYTHONPATH) and locally against any engine tree
(the Gitea dev tree for the pre-sync negative proof: from the engine
repo root, ``PYTHONPATH=apps python <catalog>/tools/validate_catalog.py
--root <catalog>``). One script for both, so the local proof runs what
CI runs. Two checks:

1. Index <-> file consistency (the catalog contract): the filename is
   derived from the service key (recipe-pw__<service>.yaml, the
   engine's own config.recipe_filename_for convention, so index.json
   carries no "file" field) and matches the YAML's serviceName; every
   file is listed in index.json and vice versa; the sha256 matches the
   file bytes.

2. The engine's full gate over every recipe file:
   ``billcollector.recipes.validate_recipe`` (the schema + the
   goto-first, login, variable, method, safety and notice contracts) -
   the app's authoritative gate, run against the engine the CI cloned,
   so no vendored schema copy can drift.

Exit code 0: the catalog is consistent and the gate passed (exemptions
reported on their own lines). Exit code 1: at least one error (all
printed, then the summary).
"""

import argparse
import copy
import hashlib
import json
import os
import pathlib
import sys
import tempfile

import yaml

from billcollector import config
from billcollector import recipes as engine_recipes

PREFIX = "recipe-pw__"
REQUIRED_KEYS = (
    "service", "name", "description", "sha256",
    "version", "origin", "updated", "source",
)
ORIGINS = ("community", "maintainer")

# Temporary exemption (R2 C2). Removal trigger: R2 C4 rewrites the three
# recipes to the bounded bind_invoice_keys method and deletes this
# constant (the gate then runs unexempted over the whole catalog). The
# listed official recipes still bind invoice keys with raw-YAML-JS
# evaluate. An exemption skips ONLY the method-surface layers - the
# schema's closed playwrightMethod enum (extended by EXEMPT_METHODS for
# the exempt re-check) and the engine's validate_safety_method_surface -
# and only inside validate_surface_exempt's single re-check call; every
# other check (the rest of the schema and contracts, control words,
# goto-first, and all the index/sha256 checks) still applies, and an
# exemption that does not explain the full failure fails CI. A recipe
# not listed here that fails the gate fails CI (deny-by-default).
EXEMPT_EVALUATE = {
    "cc_genevois": ("evaluate: invoice-key binding - known exception, "
                    "superseded by the bounded bind_invoice_keys method "
                    "(R2 C3/C4); remove this exemption when the recipe "
                    "is rewritten"),
    "freebox": ("evaluate: invoice-key binding - known exception, "
                "superseded by the bounded bind_invoice_keys method "
                "(R2 C3/C4); remove this exemption when the recipe "
                "is rewritten"),
    "fulli": ("evaluate: invoice-key binding - known exception, "
              "superseded by the bounded bind_invoice_keys method "
              "(R2 C3/C4); remove this exemption when the recipe "
              "is rewritten"),
}
EXEMPT_METHODS = ("evaluate",)


def filename_for(service: str) -> str:
    return f"{PREFIX}{service.lower().replace(' ', '_')}.yaml"


def check_index(root: pathlib.Path, errors: list) -> int:
    """The index <-> file consistency check; returns the entry count."""
    try:
        index = json.loads(
            (root / "index.json").read_text(encoding="utf-8")
        )
        entries = index["recipes"]
    except Exception as exc:
        sys.exit(f"index.json unreadable: {exc}")

    listed = set()
    for entry in entries:
        service = entry.get("service")
        if not service:
            errors.append(f"entry without a service key: {entry!r}")
            continue
        for key in REQUIRED_KEYS:
            if key not in entry:
                errors.append(f"{service}: index entry missing '{key}'")
        if entry.get("origin") not in ORIGINS:
            errors.append(f"{service}: origin must be one of {ORIGINS}")
        fname = filename_for(service)
        listed.add(fname)
        path = root / fname
        if not path.exists():
            errors.append(f"{service}: {fname} is listed but missing")
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry.get("sha256"):
            errors.append(f"{service}: sha256 does not match the file bytes")
        try:
            doc = yaml.safe_load(data)
        except Exception as exc:
            errors.append(f"{service}: YAML parse error: {exc}")
            continue
        names = [s.get("serviceName") for s in (doc or {}).get("services", [])]
        if service not in names:
            errors.append(
                f"{service}: serviceName {names} does not match the service key"
            )

    actual = {p.name for p in root.glob(f"{PREFIX}*.yaml")}
    for fname in sorted(actual - listed):
        errors.append(f"unlisted recipe file: {fname}")
    return len(entries)


def _exempt_schema(schema):
    """A copy of the engine schema whose closed playwrightMethod enum
    additionally admits EXEMPT_METHODS - the layer-1 surface bypass of
    the temporary exemption. A pre-R1 engine schema with an open
    (enum-less) method property needs no extension: the surface check
    bypass alone suffices."""
    schema = copy.deepcopy(schema)
    method = (schema.get("definitions", {}).get("playwrightMethod", {})
              .get("properties", {}).get("method", {}))
    enum = method.get("enum")
    if isinstance(enum, list):
        enum.extend(name for name in EXEMPT_METHODS if name not in enum)
    return schema


def validate_surface_exempt(text: str, schema) -> tuple:
    """The engine's validate_recipe with ONLY the method-surface layers
    bypassed (the exemption's exact scope): the schema enum extended by
    EXEMPT_METHODS for this one call, and the safety method-surface
    check disabled for this one call (restored in finally). The
    exemption must explain the recipe's failure - if this re-check
    fails, the exemption does not cover the recipe and CI must fail
    with both errors."""
    fd, schema_path = tempfile.mkstemp(suffix=".yaml", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            yaml.safe_dump(_exempt_schema(schema), f, allow_unicode=True)
        # A pre-R1 engine has no safety surface check at all: nothing to
        # bypass there (only the enum extension, if the schema has one).
        original = getattr(
            engine_recipes, "validate_safety_method_surface", None)
        if original is not None:
            engine_recipes.validate_safety_method_surface = (
                lambda recipe: None)
        try:
            return engine_recipes.validate_recipe(text, schema_path)
        finally:
            if original is not None:
                engine_recipes.validate_safety_method_surface = original
    finally:
        os.unlink(schema_path)


def check_gate(root: pathlib.Path, errors: list) -> tuple:
    """The engine's full gate over every recipe file; returns
    (passed, exempt) counts. Exemptions are reported per recipe; a
    failure that the exemption does not cover, and every failure of a
    non-exempt recipe, is an error (deny-by-default)."""
    try:
        schema = yaml.safe_load(
            pathlib.Path(config.RECIPE_SCHEMA).read_text(encoding="utf-8"))
    except Exception as exc:
        sys.exit(f"cannot read the engine schema: {exc}")

    passed = exempt = 0
    for path in sorted(root.glob(f"{PREFIX}*.yaml")):
        service = path.name[len(PREFIX):-len(".yaml")]
        text = path.read_text(encoding="utf-8")
        ok, error, _data = engine_recipes.validate_recipe(text)
        if ok:
            passed += 1
            print(f"gate pass: {service}")
            continue
        if service in EXEMPT_EVALUATE:
            ok2, error2, _data2 = validate_surface_exempt(text, schema)
            if ok2:
                exempt += 1
                print(f"gate exempt: {service} - {EXEMPT_EVALUATE[service]}")
                continue
            errors.append(
                f"{service}: the exemption does not cover the failure "
                f"(full gate: {error}; method-surface bypassed: {error2})")
            continue
        errors.append(f"{service}: {error}")
    return passed, exempt


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate the BillCollector recipes catalog.")
    parser.add_argument(
        "--root",
        default=str(pathlib.Path(__file__).resolve().parent.parent),
        help="the catalog root (default: this repo's root)")
    args = parser.parse_args()
    root = pathlib.Path(args.root)

    errors = []
    entries = check_index(root, errors)
    passed, exempt = check_gate(root, errors)

    if errors:
        print("\n".join(errors))
        print(f"FAIL: {len(errors)} error(s); "
              f"{passed} gate pass, {exempt} exempt")
        sys.exit(1)
    print(f"OK: {entries} recipes consistent with the index, "
          f"engine gate passed ({passed} clean, {exempt} exempt)")


if __name__ == "__main__":
    main()
