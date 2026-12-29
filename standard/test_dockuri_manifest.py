# SPDX-License-Identifier: Apache-2.0
"""Conformance and live read-only invocation tests for standard/dockuri.json."""

from __future__ import annotations

import importlib
import inspect
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STD_DIR = ROOT / "standard"
MANIFEST_PATH = STD_DIR / "dockuri.json"
SECRET_PATTERN = re.compile(
    r"(?:"
    + "gh"
    + r"p_|"
    + "github_"
    + r"pat_|"
    + "sk"
    + r"-[A-Za-z0-9_-]{12,}|"
    + "AK"
    + r"IA[0-9A-Z]{16}|"
    + "PRIV"
    + r"ATE KEY|"
    + r"bearer\s+[A-Za-z0-9._-]{16,})",
    re.IGNORECASE,
)


def _load_strict(path: Path) -> dict:
    def unique_object(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


class TicketLifecycleDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-ticket-lifecycle")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/ticket-lifecycle")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 6)
        self.assertEqual(len({op["id"] for op in ops}), 6)
        self.assertEqual(len({op["uri"] for op in ops}), 6)

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-ticket-lifecycle/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)

    def test_all_six_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(STD_DIR) not in sys.path:
            sys.path.insert(0, str(STD_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("standard/"), rel_path)
            mod_name = rel_path.removeprefix("standard/").removesuffix(".py")
            module = importlib.import_module(mod_name)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            self.assertTrue(set(op["inputSchema"]["required"]).issubset(params))
            self.assertTrue(set(op["inputSchema"]["properties"]).issubset(params))
            resolved[op["id"]] = target

        import split_plan

        run_all_res = resolved["ticket_lifecycle_run_all"]()
        lease_res = resolved["ticket_lifecycle_lease_run_all"]()
        self_test_res = resolved["ticket_lifecycle_split_plan_self_test"]()
        self.assertTrue(run_all_res["ok"])
        self.assertTrue(lease_res["ok"])
        self.assertTrue(self_test_res["ok"])

        example = split_plan.example_document()
        validated = resolved["ticket_lifecycle_validate_split_plan"](example)
        self.assertTrue(validated)
        projection = resolved["ticket_lifecycle_pending_projection"](example)
        self.assertIn("pendingTickets", projection)
        self.assertIn("planDigest", projection)
        digest = resolved["ticket_lifecycle_split_plan_digest"](example)
        self.assertTrue(digest.startswith("sha256:"))
        self.assertEqual(len(digest), 71)

        schemas = {op["id"]: op["outputSchema"] for op in manifest["operations"]}
        for op_id, schema in schemas.items():
            self._assert_closed_output_schema(schema, op_id)
        self._assert_matches_schema(run_all_res, schemas["ticket_lifecycle_run_all"], "run_all")
        self._assert_matches_schema(lease_res, schemas["ticket_lifecycle_lease_run_all"], "lease")
        self._assert_matches_schema(
            self_test_res, schemas["ticket_lifecycle_split_plan_self_test"], "split_self_test"
        )
        self._assert_matches_schema(
            validated, schemas["ticket_lifecycle_validate_split_plan"], "validate_split"
        )
        self._assert_matches_schema(
            projection, schemas["ticket_lifecycle_pending_projection"], "pending_projection"
        )
        self._assert_matches_schema(digest, schemas["ticket_lifecycle_split_plan_digest"], "digest")

    def _assert_closed_output_schema(self, schema: dict, context: str) -> None:
        self.assertIsInstance(schema, dict, context)
        schema_type = schema.get("type")
        if schema_type == "object":
            props = schema.get("properties")
            additional = schema.get("additionalProperties")
            if isinstance(props, dict) and props:
                self.assertIs(additional, False, f"{context}: object must close extra keys")
                for key, sub in props.items():
                    self._assert_closed_output_schema(sub, f"{context}.{key}")
            else:
                self.assertIsInstance(additional, dict, f"{context}: bare object forbidden")
                self._assert_closed_output_schema(additional, f"{context}.additionalProperties")
        elif schema_type == "array":
            items = schema.get("items")
            self.assertIsInstance(items, dict, f"{context}: array items required")
            self._assert_closed_output_schema(items, f"{context}.items")
        elif isinstance(schema_type, list):
            for entry in schema_type:
                self.assertIn(entry, {"string", "integer", "number", "boolean", "null"}, context)
        else:
            self.assertIn(schema_type, {"string", "integer", "number", "boolean", "null"}, context)

    def _assert_matches_schema(self, value: object, schema: dict, context: str) -> None:
        schema_type = schema.get("type")
        allowed = schema_type if isinstance(schema_type, list) else [schema_type]
        if value is None:
            self.assertIn("null", allowed, context)
            return
        if "boolean" in allowed and isinstance(value, bool):
            return
        if "integer" in allowed and type(value) is int:
            return
        if "string" in allowed and isinstance(value, str):
            return
        if "array" in allowed and isinstance(value, list):
            for idx, item in enumerate(value):
                self._assert_matches_schema(item, schema["items"], f"{context}[{idx}]")
            return
        if "object" in allowed and isinstance(value, dict):
            props = schema.get("properties")
            required = set(schema.get("required", []))
            self.assertTrue(required.issubset(value.keys()), f"{context}: missing required")
            self.assertTrue(set(value.keys()).issubset(props.keys()), f"{context}: extra keys")
            for key, item in value.items():
                self._assert_matches_schema(item, props[key], f"{context}.{key}")
            return
        self.fail(f"{context}: value {value!r} does not match {schema!r}")


if __name__ == "__main__":
    unittest.main()
