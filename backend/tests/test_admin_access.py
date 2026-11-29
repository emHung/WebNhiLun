from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx
from fastapi import FastAPI

from app.api import router
from app.core.database import get_db
from app.core.security import get_current_user, require_roles


class AdminAccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_regular_roles_and_unverified_admin_cannot_call_admin_api(self):
        app = FastAPI()
        app.include_router(router)
        calls = []

        async def unexpected_db():
            calls.append('db')
            raise AssertionError('Denied request must not reach database')

        app.dependency_overrides[get_db] = unexpected_db
        with patch('app.core.security.get_settings', return_value=SimpleNamespace(admin_mfa_required=True)):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                for role, aal in (('volunteer', 'aal2'), ('organizer', 'aal2'), ('admin', 'aal1')):
                    async def current(role=role, aal=aal):
                        return SimpleNamespace(role=role, aal=aal)
                    app.dependency_overrides[get_current_user] = current
                    response = await client.get('/api/v1/admin/metrics')
                    self.assertEqual(response.status_code, 403)
        self.assertEqual(calls, [])

    async def test_verified_admin_passes_role_dependency(self):
        user = SimpleNamespace(role='admin', aal='aal2')
        with patch('app.core.security.get_settings', return_value=SimpleNamespace(admin_mfa_required=True)):
            self.assertIs(await require_roles('admin')(user), user)
