import unittest
from unittest.mock import patch

import httpx
from starlette.responses import JSONResponse

from app.core.config import Settings
from app.core.http_security import RequestProtection
from app.core.product_scope import DEFERRED_API_PREFIXES, is_enabled_api


class ProductScopeTests(unittest.TestCase):
    def test_deferred_features_disabled_in_simple_mode(self):
        for path in DEFERRED_API_PREFIXES:
            with self.subTest(path=path):
                self.assertFalse(is_enabled_api(path, "simple"))
                self.assertFalse(is_enabled_api(path + "/record", "simple"))
                self.assertTrue(is_enabled_api(path, "full"))

    def test_core_features_remain_enabled(self):
        for path in ("/api/v1/auth/login", "/api/v1/auth/me", "/api/v1/me/profile", "/api/v1/activities", "/api/v1/me/applications", "/api/v1/organizer/organization/document", "/api/v1/organizer/applicants", "/api/v1/admin/organizations", "/api/v1/admin/activities/pending", "/api/v1/admin/audit-logs", "/api/v1/me/certificates", "/api/v1/certificates/verify/code", "/api/v1/notifications"):
            with self.subTest(path=path):
                self.assertTrue(is_enabled_api(path, "simple"))

    def test_default_mode_and_validation(self):
        self.assertEqual(Settings(_env_file=None).app_mode, "simple")
        self.assertTrue(is_enabled_api("/api/v1/stories-other", "simple"))


class ProductScopeMiddlewareTests(unittest.IsolatedAsyncioTestCase):
    async def test_disabled_api_never_reaches_handler(self):
        calls = []

        async def app(scope, receive, send):
            calls.append(scope["path"])
            await JSONResponse({"reached_handler": True})(scope, receive, send)

        for mode in ("simple", "full"):
            settings = Settings(_env_file=None, app_mode=mode)
            with patch("app.core.http_security.get_settings", return_value=settings):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=RequestProtection(app)), base_url="http://localhost") as client:
                    for path in DEFERRED_API_PREFIXES:
                        response = await client.post(path, json={})
                        self.assertEqual(response.status_code, 404 if mode == "simple" else 200)
                        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
                    self.assertEqual((await client.get("/api/v1/activities")).status_code, 200)
            self.assertEqual(len(calls), 1 if mode == "simple" else len(DEFERRED_API_PREFIXES) + 2)
