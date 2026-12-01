import ast
import json
from pathlib import Path
import unittest
import httpx

from app.main import app

APP = Path(__file__).resolve().parents[1] / "app"


class ThreeLayerTests(unittest.TestCase):
    def test_existing_api_contract_is_preserved(self):
        fixture = Path(__file__).parent / "fixtures/legacy_openapi_contract.json"
        expected = json.loads(fixture.read_text(encoding="utf-8"))
        actual = app.openapi()
        for path, methods in expected["paths"].items():
            for method, operation in methods.items():
                with self.subTest(path=path, method=method):
                    current = dict(actual["paths"][path][method])
                    current.pop("tags", None)
                    self.assertEqual(current, operation)
        for name, schema in expected["schemas"].items():
            self.assertEqual(actual["components"]["schemas"][name], schema, name)

    def test_routers_are_http_adapters_without_sql(self):
        for path in [*APP.joinpath("routers").glob("*.py"), APP / "auth_routes.py"]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(
                        node.func.attr,
                        {
                            "execute",
                            "fetch",
                            "fetchrow",
                            "fetchval",
                            "transaction",
                            "acquire",
                        },
                        str(path),
                    )

    def test_services_delegate_sql_and_repositories_do_not_import_upstream_layers(self):
        for path in APP.joinpath("services").glob("*_service.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(
                        node.func.attr,
                        {"execute", "fetch", "fetchrow", "fetchval", "executemany"},
                        str(path),
                    )
                if isinstance(node, ast.ImportFrom):
                    self.assertFalse(
                        (node.module or "").startswith("app.routers"), str(path)
                    )
        for path in APP.joinpath("repositories").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom):
                    self.assertFalse(
                        (node.module or "").startswith(
                            ("fastapi", "app.services", "app.routers")
                        ),
                        str(path),
                    )

    def test_probe_routes_do_not_pollute_openapi(self):
        self.assertNotIn("/mcp{rest}", app.openapi()["paths"])
        self.assertNotIn("/.well-known/{rest}", app.openapi()["paths"])


class SwaggerPolicyTests(unittest.IsolatedAsyncioTestCase):
    async def test_swagger_can_load_assets_while_json_policy_stays_restrictive(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
            docs = await client.get("/docs")
            self.assertEqual(docs.status_code, 200)
            self.assertIn("script-src", docs.headers["content-security-policy"])
            self.assertIn("https://cdn.jsdelivr.net", docs.headers["content-security-policy"])
            health = await client.get("/api/v1/health")
            self.assertNotIn("script-src", health.headers["content-security-policy"])
