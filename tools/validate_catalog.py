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

Exit code 0: the catalog is consistent and the gate passed. Exit code
1: at least one error (all printed, then the summary).
"""

import argparse
import datetime
import hashlib
import json
import pathlib
import sys

import yaml

from billcollector import recipes as engine_recipes

PREFIX = "recipe-pw__"
REQUIRED_KEYS = (
    "service", "name", "description", "sha256",
    "version", "origin", "updated", "source",
)
ORIGINS = ("community", "maintainer")
# Optional, non-contract keys. They are validated only when present so the
# app's one-click flow can write them without breaking older apps that
# ignore extra keys, and so REQUIRED_KEYS (the contract) stays unchanged.
OPTIONAL_KEYS = ("country", "verified_at", "verified_by")
# ISO 3166-1 alpha-2 codes (the 249 officially-assigned; the user-assigned
# Kosovo "XK" is not ISO-official and is excluded). Mirrors
# apps/billcollector/iso_countries.py in the engine so this CI gate and the
# app never disagree about what a country code may be.
ISO_COUNTRY_CODES = frozenset((
    "AD", "AE", "AF", "AG", "AI", "AL", "AM", "AO", "AQ", "AR", "AS", "AT",
    "AU", "AW", "AX", "AZ", "BA", "BB", "BD", "BE", "BF", "BG", "BH", "BI",
    "BJ", "BL", "BM", "BN", "BO", "BQ", "BR", "BS", "BT", "BV", "BW", "BY",
    "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM", "CN",
    "CO", "CR", "CU", "CV", "CW", "CX", "CY", "CZ", "DE", "DJ", "DK", "DM",
    "DO", "DZ", "EC", "EE", "EG", "EH", "ER", "ES", "ET", "FI", "FJ", "FK",
    "FM", "FO", "FR", "GA", "GB", "GD", "GE", "GF", "GG", "GH", "GI", "GL",
    "GM", "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW", "GY", "HK", "HM",
    "HN", "HR", "HT", "HU", "ID", "IE", "IL", "IM", "IN", "IO", "IQ", "IR",
    "IS", "IT", "JE", "JM", "JO", "JP", "KE", "KG", "KH", "KI", "KM", "KN",
    "KP", "KR", "KW", "KY", "KZ", "LA", "LB", "LC", "LI", "LK", "LR", "LS",
    "LT", "LU", "LV", "LY", "MA", "MC", "MD", "ME", "MF", "MG", "MH", "MK",
    "ML", "MM", "MN", "MO", "MP", "MQ", "MR", "MS", "MT", "MU", "MV", "MW",
    "MX", "MY", "MZ", "NA", "NC", "NE", "NF", "NG", "NI", "NL", "NO", "NP",
    "NR", "NU", "NZ", "OM", "PA", "PE", "PF", "PG", "PH", "PK", "PL", "PM",
    "PN", "PR", "PS", "PT", "PW", "PY", "QA", "RE", "RO", "RS", "RU", "RW",
    "SA", "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL", "SM",
    "SN", "SO", "SR", "SS", "ST", "SV", "SX", "SY", "SZ", "TC", "TD", "TF",
    "TG", "TH", "TJ", "TK", "TL", "TM", "TN", "TO", "TR", "TT", "TV", "TW",
    "TZ", "UA", "UG", "UM", "US", "UY", "UZ", "VA", "VC", "VE", "VG", "VI",
    "VN", "VU", "WF", "WS", "YE", "YT", "ZA", "ZM", "ZW",
))


def filename_for(service: str) -> str:
    return f"{PREFIX}{service.lower().replace(' ', '_')}.yaml"


def check_optional_keys(entry: dict, service: str, errors: list) -> None:
    """Validate the optional country / verified_at / verified_by keys.

    These are not part of the catalog contract (REQUIRED_KEYS); they are
    checked only when present and invalid, so the one-click flow can add
    them without breaking older apps that ignore extra keys."""
    country = entry.get("country")
    if country is not None and (
        not isinstance(country, str) or country not in ISO_COUNTRY_CODES
    ):
        errors.append(
            f"{service}: country must be an ISO 3166-1 alpha-2 code "
            f"(got {country!r})"
        )
    verified_at = entry.get("verified_at")
    if verified_at is not None:
        try:
            datetime.datetime.strptime(verified_at, "%Y-%m-%d")
        except (TypeError, ValueError):
            errors.append(
                f"{service}: verified_at must be YYYY-MM-DD "
                f"(got {verified_at!r})"
            )
    verified_by = entry.get("verified_by")
    if verified_by is not None and verified_by not in ORIGINS:
        errors.append(
            f"{service}: verified_by must be one of {ORIGINS} "
            f"(got {verified_by!r})"
        )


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
        check_optional_keys(entry, service, errors)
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


def check_gate(root: pathlib.Path, errors: list) -> int:
    """The engine's full gate over every recipe file; returns the passed
    count. A recipe that fails the gate fails CI (deny-by-default)."""
    passed = 0
    for path in sorted(root.glob(f"{PREFIX}*.yaml")):
        service = path.name[len(PREFIX):-len(".yaml")]
        text = path.read_text(encoding="utf-8")
        ok, error, _data = engine_recipes.validate_recipe(text)
        if ok:
            passed += 1
            print(f"gate pass: {service}")
            continue
        errors.append(f"{service}: {error}")
    return passed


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
    passed = check_gate(root, errors)

    if errors:
        print("\n".join(errors))
        print(f"FAIL: {len(errors)} error(s); {passed} gate pass")
        sys.exit(1)
    print(f"OK: {entries} recipes consistent with the index, "
          f"engine gate passed ({passed} clean)")


if __name__ == "__main__":
    main()
