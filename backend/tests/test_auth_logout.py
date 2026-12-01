from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import HTTPException
from starlette.requests import Request

from app.services import authentication_service as service
from app.core import security
from fastapi.security import HTTPAuthorizationCredentials


class LogoutTests(unittest.IsolatedAsyncioTestCase):
    async def test_admin_can_logout_before_mfa_but_cannot_open_admin(self):
        claims = {
            "sub": "00000000-0000-0000-0000-000000000001",
            "session_id": "00000000-0000-0000-0000-000000000002",
            "aal": "aal1",
        }
        profile = {
            "id": claims["sub"],
            "role": "admin",
            "name": "Fixture",
            "email": "fixture@example.invalid",
        }
        settings = SimpleNamespace(
            session_max_age_seconds=3600,
            session_idle_seconds=600,
            admin_mfa_required=True,
        )
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="fixture"
        )
        with patch.object(
            security, "_verified_claims", return_value=claims
        ), patch.object(security, "get_settings", return_value=settings), patch.object(
            security.repository,
            "get_current_user_select_record",
            new=AsyncMock(return_value=True),
        ), patch.object(
            security.repository,
            "get_current_user_select_profiles",
            new=AsyncMock(return_value=profile),
        ):
            user = await security.get_current_user(
                Request({"type": "http", "path": "/api/v1/auth/logout", "headers": []}),
                credentials,
                object(),
            )
            self.assertEqual(user.role, "admin")
            with self.assertRaises(HTTPException) as error:
                await security.get_current_user(
                    Request({"type": "http", "path": "/api/v1/admin/metrics", "headers": []}),
                    credentials,
                    object(),
                )
            self.assertEqual(error.exception.status_code, 403)

    async def invoke(self, response=None, error=None):
        client = AsyncMock()
        client.__aenter__.return_value = client
        if error:
            client.post.side_effect = error
        else:
            client.post.return_value = response
        settings = SimpleNamespace(
            supabase_url="https://fixture.supabase.co",
            supabase_publishable_key="fixture-public",
        )
        request = Request(
            {
                "type": "http",
                "headers": [(b"authorization", b"Bearer fixture-access-token")],
            }
        )
        with patch.object(service, "get_settings", return_value=settings), patch.object(
            service.httpx, "AsyncClient", return_value=client
        ):
            result = await service.logout(request, SimpleNamespace())
        return result, client

    async def test_logout_revokes_only_current_session_without_returning_tokens(self):
        result, client = await self.invoke(httpx.Response(204))
        self.assertEqual(result, {"success": True, "data": {"signed_out": True}})
        self.assertEqual(
            client.post.call_args.args[0],
            "https://fixture.supabase.co/auth/v1/logout?scope=local",
        )
        self.assertEqual(
            client.post.call_args.kwargs["headers"]["Authorization"],
            "Bearer fixture-access-token",
        )

    async def test_provider_error_does_not_expose_response(self):
        for status in (302, 400, 401, 500):
            with self.assertRaises(HTTPException) as error:
                await self.invoke(
                    httpx.Response(status, text="private provider diagnostic")
                )
            self.assertNotIn("private provider diagnostic", str(error.exception.detail))

    async def test_transport_error_is_service_unavailable(self):
        with self.assertRaises(HTTPException) as error:
            await self.invoke(error=httpx.ConnectError("private connection detail"))
        self.assertEqual(error.exception.status_code, 503)
