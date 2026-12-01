"""Offline exporter contract; never starts ASGI lifespan or connects to services."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("teacher_export", ROOT / "scripts/export_teacher_api.py")
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


class PostmanExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(socket.socket, "connect", side_effect=AssertionError("Network forbidden")):
            cls.schema = exporter.load_openapi()
        cls.collection, cls.environment, cls.inventory = exporter.build(cls.schema)
        cls.items = [i for folder in cls.collection["item"] for i in folder["item"]]

    def test_exact_endpoint_coverage_and_tags(self):
        expected = {(m.upper(), p) for p, item in self.schema["paths"].items() for m in item if m in exporter.METHODS}
        self.assertEqual(set(self.inventory), expected)
        self.assertEqual(len(self.items), len(expected))
        self.assertEqual({i["name"] for i in self.items}, {f"{m} {p}" for m, p in expected})
        for folder in self.collection["item"]:
            for item in folder["item"]:
                method, path = item["name"].split(" ", 1)
                self.assertEqual(folder["name"], self.schema["paths"][path][method.lower()].get("tags", ["untagged"])[0])

    def test_all_environment_values_blank_and_no_token_persistence(self):
        self.assertTrue(all(v["value"] == "" for v in self.environment["values"]))
        keys = {v["key"] for v in self.environment["values"]}
        self.assertTrue({"baseUrl", "accessToken", "volunteerToken", "organizerToken", "adminToken"} <= keys)
        text = json.dumps(self.collection)
        for forbidden in ("console.log", "pm.environment.set", "pm.collectionVariables.set", "pm.globals.set", "setNextRequest", "service_role", "eyJ"):
            self.assertNotIn(forbidden, text)
        login = next(i for i in self.items if i["name"] == "POST /api/v1/auth/login")
        self.assertIn("pm.variables.set", json.dumps(login))
        self.assertIn("{{password}}", login["request"]["body"]["raw"])

    def test_every_write_and_pdf_is_guarded_by_exact_request_name(self):
        for item in self.items:
            if item["request"]["method"] not in {"GET", "HEAD", "OPTIONS"} or item["name"] == "GET /api/v1/certificates/{code}/pdf":
                guard = next(e for e in item["event"] if e["listen"] == "prerequest")
                source = "\n".join(guard["script"]["exec"])
                self.assertIn("pm.execution.skipRequest()", source)
                self.assertIn(json.dumps(item["name"]), source)

    def test_pdf_guard_requires_exact_allow_request_and_leaves_plain_get_unguarded(self):
        pdf = next(i for i in self.items if i["name"] == "GET /api/v1/certificates/{code}/pdf")
        guard = next(e for e in pdf["event"] if e["listen"] == "prerequest")
        self.assertEqual("\n".join(guard["script"]["exec"]),
                         'if (pm.variables.get(\'allowRequest\') !== "GET /api/v1/certificates/{code}/pdf") {\n  pm.execution.skipRequest();\n}')
        ordinary = next(i for i in self.items if i["name"] == "GET /api/v1/me/certificates")
        self.assertFalse(any(e["listen"] == "prerequest" for e in ordinary["event"]))

    def test_route_specific_success_and_downloads(self):
        for item in self.items:
            method, path = item["name"].split(" ", 1)
            op = self.schema["paths"][path][method.lower()]
            statuses = [int(s) for s in op["responses"] if s.isdigit() and 200 <= int(s) < 300] or [200]
            source = "\n".join(next(e for e in item["event"] if e["listen"] == "test")["script"]["exec"])
            self.assertIn(f"oneOf({json.dumps(statuses)})", source)
            if path.endswith("/pdf"):
                self.assertIn("application/pdf", source)
                self.assertNotIn("JSON response", source)
            if path.endswith(("export-csv", "audit-logs/export")):
                self.assertIn("text/csv", source)
                self.assertNotIn("JSON response", source)

    def test_schema_bodies_and_uploads(self):
        for item in self.items:
            method, path = item["name"].split(" ", 1)
            op = self.schema["paths"][path][method.lower()]
            if "requestBody" not in op:
                continue
            content = exporter.resolve(self.schema, op["requestBody"])["content"]
            body = item["request"]["body"]
            if "application/json" in content:
                data = json.loads(body["raw"])
                model = exporter.resolve(self.schema, content["application/json"]["schema"])
                self.assertTrue(set(model.get("required", [])) <= set(data))
            elif "multipart/form-data" in content:
                self.assertEqual(body["mode"], "formdata")
                self.assertTrue(all(f.get("src", []) == [] for f in body["formdata"]))

    def test_no_private_env_read_or_network_and_deterministic(self):
        from app.core.config import Settings
        original = Settings.__init__
        def checked_init(instance, *args, **kwargs):
            self.assertIsNone(kwargs.get("_env_file", "unsafe"))
            return original(instance, *args, **kwargs)
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"SUPABASE_SECRET_KEY": "DO_NOT_EXPORT_CANARY", "APP_ENV": "production"}), patch.object(Settings, "__init__", checked_init), patch.object(socket.socket, "connect", side_effect=AssertionError("Network forbidden")):
            output = Path(temp)
            count = exporter.export(output)
            before = {p.name: p.read_bytes() for p in output.iterdir()}
            self.assertEqual(count, len(self.inventory))
            exporter.export(output)
            self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})
            self.assertNotIn("DO_NOT_EXPORT_CANARY", b"".join(before.values()).decode())
            self.assertEqual(json.loads(before["openapi.json"]), self.schema)

    def test_204_without_json_assertion(self):
        schema = {"paths": {"/thing": {"delete": {"responses": {"204": {"description": "Deleted"}}}}}}
        collection, _, _ = exporter.build(schema)
        source = json.dumps(collection)
        self.assertIn("Empty 204 body", source)
        self.assertNotIn("JSON response", source)

    def test_delivered_artifacts_match_current_schema(self):
        folder = ROOT / "docs/api"
        for filename, expected in (("openapi.json", self.schema), ("teacher.postman_collection.json", self.collection), ("teacher.postman_environment.json", self.environment)):
            self.assertEqual(json.loads((folder / filename).read_text(encoding="utf-8")), expected, f"Regenerate {filename} after route changes")

    def test_all_placeholders_declared(self):
        import re
        placeholders = set(re.findall(r"\{\{([A-Za-z_][A-Za-z_0-9]*)\}\}", json.dumps(self.collection)))
        self.assertTrue(placeholders <= {v["key"] for v in self.environment["values"]})


if __name__ == "__main__":
    unittest.main()
