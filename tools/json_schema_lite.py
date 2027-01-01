#!/usr/bin/env python3
"""
Check a JSON document against a JSON Schema, with the standard library.

tools/build_kill_chain_json.py uses this to hold kill-chains.json to
kill-chains.schema.json. The gates install nothing, so the reference
validator is not available to them. This one implements the part of JSON
Schema 2020-12 that schema uses and refuses the rest: a schema that uses a
keyword outside the list below raises Unsupported, so the schema cannot state
a rule that nothing checks.

Checked: type, properties, required, additionalProperties (false only),
items, enum, const, pattern, minLength, minItems, minimum, uniqueItems, and
$ref to "#/$defs/<name>". Read and ignored: $schema, $id, $defs, $comment,
title, description, examples.

Patterns are run as Python regular expressions, unanchored, as JSON Schema
says. Keep a pattern to what Python and ECMAScript read the same way.

    python3 tools/json_schema_lite.py --self-test          # planted controls
    python3 tools/json_schema_lite.py DOCUMENT SCHEMA      # exit 1 and list the errors

`--self-test` runs in validate-html.yml.

Standard library only. This file writes nothing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

IGNORED = {"$schema", "$id", "$defs", "$comment", "title", "description", "examples"}
CHECKED = {"type", "properties", "required", "additionalProperties", "items", "enum", "const", "pattern",
           "minLength", "minItems", "minimum", "uniqueItems", "$ref"}
TYPES = {"object", "array", "string", "integer", "number", "boolean", "null"}
REF_PREFIX = "#/$defs/"


class SchemaError(Exception):
    """The schema itself is wrong."""


class Unsupported(SchemaError):
    """The schema uses something this validator does not check."""


def validate(instance, schema: dict) -> list[str]:
    """Every way `instance` breaks `schema`, as "<json pointer>: <message>".
    An empty list means it is valid. Raises SchemaError when the schema is
    broken and Unsupported when it uses a keyword outside the checked list."""
    _vet(schema, "(schema)")
    errors: list[str] = []
    _check(instance, schema, schema, "", errors)
    return errors


def _vet(schema, where: str) -> None:
    """Refuse a schema this validator cannot fully check, wherever in it the
    problem sits, so a rule the document never reaches is still read."""
    if not isinstance(schema, dict):
        raise Unsupported(f"{where}: a schema must be an object, got {schema!r}")
    for key, value in schema.items():
        if key not in CHECKED and key not in IGNORED:
            raise Unsupported(f"{where}: the keyword '{key}' is not checked by this validator")
        if key == "type":
            for name in value if isinstance(value, list) else [value]:
                if name not in TYPES:
                    raise SchemaError(f"{where}: '{name}' is not a JSON type")
        elif key == "additionalProperties" and value is not False:
            raise Unsupported(f"{where}: additionalProperties is checked only when it is false")
        elif key == "$ref" and not (isinstance(value, str) and value.startswith(REF_PREFIX)):
            raise Unsupported(f"{where}: $ref must start with {REF_PREFIX}, got {value!r}")
        elif key == "pattern":
            try:
                re.compile(value)
            except re.error as exc:
                raise SchemaError(f"{where}: the pattern {value!r} does not compile: {exc}") from exc
        elif key in ("properties", "$defs"):
            for name, sub in value.items():
                _vet(sub, f"{where}/{key}/{name}")
        elif key == "items":
            _vet(value, f"{where}/items")


def _is(instance, name: str) -> bool:
    if name == "object":
        return isinstance(instance, dict)
    if name == "array":
        return isinstance(instance, list)
    if name == "string":
        return isinstance(instance, str)
    if name == "boolean":
        return isinstance(instance, bool)
    if name == "null":
        return instance is None
    if isinstance(instance, bool):
        return False
    if name == "integer":
        return isinstance(instance, int)
    return isinstance(instance, (int, float))


def _name(instance) -> str:
    return next(name for name in ("null", "boolean", "integer", "number", "string", "array", "object") if _is(instance, name))


def _check(instance, schema: dict, root: dict, path: str, errors: list[str]) -> None:
    at = path or "(root)"
    if "$ref" in schema:
        name = schema["$ref"][len(REF_PREFIX):]
        if name not in root.get("$defs", {}):
            raise SchemaError(f"$ref {schema['$ref']}: the schema has no definition named '{name}'")
        _check(instance, root["$defs"][name], root, path, errors)
    if "type" in schema:
        allowed = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is(instance, name) for name in allowed):
            errors.append(f"{at}: expected {' or '.join(allowed)}, got {_name(instance)}")
            return
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{at}: must be {json.dumps(schema['const'])}, got {json.dumps(instance, ensure_ascii=False)[:80]}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{at}: {json.dumps(instance, ensure_ascii=False)[:80]} is not one of {json.dumps(schema['enum'])}")
    if isinstance(instance, str):
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{at}: {json.dumps(instance, ensure_ascii=False)[:80]} does not match {schema['pattern']}")
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{at}: shorter than {schema['minLength']} characters")
    if _is(instance, "number") and "minimum" in schema and instance < schema["minimum"]:
        errors.append(f"{at}: {instance} is below the minimum of {schema['minimum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{at}: fewer than {schema['minItems']} items")
        if schema.get("uniqueItems"):
            seen: dict[str, int] = {}
            for i, item in enumerate(instance):
                key = json.dumps(item, sort_keys=True)
                if key in seen:
                    errors.append(f"{at}: item /{i} repeats item /{seen[key]}")
                seen.setdefault(key, i)
        if "items" in schema:
            for i, item in enumerate(instance):
                _check(item, schema["items"], root, f"{path}/{i}", errors)
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{at}: the required key '{key}' is missing")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in properties:
                    errors.append(f"{at}: the key '{key}' is not in the schema")
        for key, sub in properties.items():
            if key in instance:
                _check(instance[key], sub, root, f"{path}/{key}", errors)


# --- self-test --------------------------------------------------------------

DEFS = {"$defs": {"slug": {"type": "string", "pattern": "^[a-z]+$"}}}

# (name, schema, instance, what every error must contain; () means valid)
CASES = [
    ("type: right", {"type": "string"}, "a", ()),
    ("type: wrong", {"type": "string"}, 1, ("(root)", "string")),
    ("type: a list of types", {"type": ["string", "null"]}, None, ()),
    ("type: outside the list", {"type": ["string", "null"]}, 3, ("(root)", "string", "null")),
    ("type: true is not an integer", {"type": "integer"}, True, ("(root)", "integer")),
    ("type: 1.5 is not an integer", {"type": "integer"}, 1.5, ("(root)", "integer")),
    ("type: 2 is a number", {"type": "number"}, 2, ()),
    ("properties: a nested value is checked", {"type": "object", "properties": {"a": {"type": "integer"}}}, {"a": "x"},
     ("/a", "integer")),
    ("required: present", {"type": "object", "required": ["a"]}, {"a": 1}, ()),
    ("required: missing", {"type": "object", "required": ["a"]}, {}, ("(root)", "'a'")),
    ("additionalProperties: an unlisted key", {"type": "object", "properties": {"a": {}}, "additionalProperties": False},
     {"a": 1, "b": 2}, ("(root)", "'b'")),
    ("additionalProperties: only listed keys", {"type": "object", "properties": {"a": {}}, "additionalProperties": False},
     {"a": 1}, ()),
    ("items: each item is checked", {"type": "array", "items": {"type": "string"}}, ["a", 2, "c"], ("/1", "string")),
    ("enum: a member", {"enum": ["technical", "beginner"]}, "beginner", ()),
    ("enum: not a member", {"enum": ["technical", "beginner"]}, "expert", ("(root)", "expert")),
    ("const: equal", {"const": "1.0.0"}, "1.0.0", ()),
    ("const: different", {"const": "1.0.0"}, "2.0.0", ("(root)", "1.0.0")),
    ("pattern: matches", {"type": "string", "pattern": "^T\\d{4}(\\.\\d{3})?$"}, "T1552.005", ()),
    ("pattern: does not match", {"type": "string", "pattern": "^T\\d{4}(\\.\\d{3})?$"}, "T15", ("(root)", "T15")),
    ("minLength: long enough", {"type": "string", "minLength": 1}, "a", ()),
    ("minLength: empty", {"type": "string", "minLength": 1}, "", ("(root)", "1")),
    ("minItems: empty list", {"type": "array", "minItems": 1}, [], ("(root)", "1")),
    ("minimum: below", {"type": "integer", "minimum": 1}, 0, ("(root)", "1")),
    ("minimum: at the bound", {"type": "integer", "minimum": 1}, 1, ()),
    ("uniqueItems: a repeat", {"type": "array", "uniqueItems": True}, ["a", "b", "a"], ("(root)", "/2")),
    ("uniqueItems: key order does not make two objects differ", {"type": "array", "uniqueItems": True},
     [{"a": 1, "b": 2}, {"b": 2, "a": 1}], ("(root)", "/1")),
    ("$ref: the definition is applied", {**DEFS, "$ref": "#/$defs/slug"}, "Capital One", ("(root)", "^[a-z]+$")),
    ("$ref: inside a property, with the path", {**DEFS, "type": "object", "properties": {"s": {"$ref": "#/$defs/slug"}}},
     {"s": 9}, ("/s", "string")),
    ("a path through a list and an object",
     {"type": "object", "properties": {"chains": {"type": "array", "items": {
         "type": "object", "required": ["slug"], "additionalProperties": False, "properties": {"slug": {"type": "string"}}}}}},
     {"chains": [{"slug": "a"}, {"slug": 2}]}, ("/chains/1/slug", "string")),
    ("several errors are all reported", {"type": "object", "required": ["a", "b"]}, {}, ("(root)",)),
]

# (name, schema, instance, the exception it must raise, what the message must contain)
BROKEN = [
    ("a keyword that is not checked", {"oneOf": [{"type": "string"}]}, "a", Unsupported, "oneOf"),
    ("an unchecked keyword the document never reaches",
     {"type": "array", "items": {"type": "string", "format": "uri"}}, [], Unsupported, "format"),
    ("an unchecked keyword inside $defs", {"$defs": {"x": {"maxLength": 3}}, "type": "string"}, "a", Unsupported, "maxLength"),
    ("additionalProperties that is not false", {"type": "object", "additionalProperties": True}, {}, Unsupported,
     "additionalProperties"),
    ("a type name that does not exist", {"type": "text"}, "a", SchemaError, "text"),
    ("$ref to a definition that is not there", {"$defs": {}, "$ref": "#/$defs/missing"}, "a", SchemaError, "missing"),
    ("$ref to another file", {"$ref": "https://example.com/other.json"}, "a", Unsupported, "example.com"),
    ("a schema that is true", True, "a", Unsupported, "True"),
]


def self_test() -> int:
    failures: list[str] = []
    for name, schema, instance, must_hold in CASES:
        try:
            errors = validate(instance, schema)
        except Exception as exc:  # noqa: BLE001 - any failure here is a failed test
            failures.append(f"{name}: raised {type(exc).__name__}: {exc}")
            continue
        if not must_hold and errors:
            failures.append(f"{name}: should be valid, got {errors}")
        elif must_hold and not errors:
            failures.append(f"{name}: should be refused, and was accepted")
        elif must_hold and not any(all(part in error for part in must_hold) for error in errors):
            failures.append(f"{name}: no error holds all of {must_hold}: {errors}")
    errors = []
    try:
        errors = validate({}, {"type": "object", "required": ["a", "b"]})
    except Exception:  # noqa: BLE001 - reported by the case above
        pass
    if len(errors) != 2:
        failures.append(f"two missing keys should give two errors, got {len(errors)}")
    for name, schema, instance, wanted, must_say in BROKEN:
        try:
            validate(instance, schema)
        except wanted as exc:
            if must_say not in str(exc):
                failures.append(f"{name}: raised, but the message does not say '{must_say}': {exc}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: raised {type(exc).__name__}, not {wanted.__name__}: {exc}")
        else:
            failures.append(f"{name}: accepted")
    if failures:
        print("json_schema_lite.py self-test FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"json_schema_lite.py self-test OK ({len(CASES)} documents, {len(BROKEN)} broken schemas)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--self-test", action="store_true", help="run the planted controls")
    ap.add_argument("document", nargs="?", type=Path, help="the JSON file to check")
    ap.add_argument("schema", nargs="?", type=Path, help="the JSON Schema to check it against")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.document and args.schema):
        ap.error("give a document and a schema, or --self-test")
    errors = validate(json.loads(args.document.read_text("utf-8")), json.loads(args.schema.read_text("utf-8")))
    for error in errors:
        print(error)
    print(f"{args.document}: {'valid' if not errors else f'{len(errors)} errors'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
