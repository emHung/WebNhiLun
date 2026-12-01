"""Opt-in real SQL workflow on a disposable local database; Supabase Auth is not emulated."""

import asyncio
from datetime import date, timedelta
import json
import os
from urllib.parse import urlsplit
from uuid import UUID, uuid4
import unittest
from unittest.mock import patch

import asyncpg
import httpx

from app.main import app
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.core.config import get_settings


@unittest.skipUnless(
    os.environ.get("TEST_POSTGRES_DSN"),
    "run backend/scripts/test_local_postgres.py for isolated DB integration",
)
class PostgresWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        runtime = os.environ["TEST_POSTGRES_DSN"]
        admin = os.environ["TEST_POSTGRES_ADMIN_DSN"]
        for dsn in (runtime, admin):
            parsed = urlsplit(dsn)
            if (
                parsed.hostname != "127.0.0.1"
                or parsed.path != "/volunteerhub_test"
                or not parsed.port
            ):
                self.fail(
                    "Integration tests require an isolated loopback volunteerhub_test database"
                )
        self.admin = await asyncpg.connect(admin, ssl=False)
        self.pool = await asyncpg.create_pool(
            runtime, ssl=False, min_size=1, max_size=4
        )
        self.ids = {
            name: uuid4()
            for name in ("owner", "other", "volunteer", "second", "admin", "pending")
        }
        for name, identity in self.ids.items():
            await self.admin.execute(
                "insert into auth.users(id,email,raw_user_meta_data) values($1,$2,$3::jsonb)",
                identity,
                f"{identity}@example.invalid",
                json.dumps({"name": name}),
            )
        await self.admin.execute(
            "update public.profiles set role='admin' where id=$1", self.ids["admin"]
        )
        self.actor = "owner"

        async def user():
            row = await self.pool.fetchrow(
                "select * from public.profiles where id=$1", self.ids[self.actor]
            )
            return CurrentUser(
                id=row["id"],
                role=row["role"],
                name=row["name"],
                email=row["email"],
                aal="aal2",
            )

        app.dependency_overrides[get_db] = lambda: self.pool
        app.dependency_overrides[get_current_user] = user
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        )

    async def asyncTearDown(self):
        app.dependency_overrides.clear()
        await self.client.aclose()
        await self.pool.close()
        await self.admin.close()

    async def request(self, method, path, actor, expected=200, **kwargs):
        self.actor = actor
        response = await self.client.request(method, "/api/v1" + path, **kwargs)
        self.assertEqual(
            response.status_code, expected, f"{method} {path}: {response.text[:600]}"
        )
        return response.json()

    async def test_full_mode_reads_use_repositories_with_valid_bindings(self):
        settings = get_settings().model_copy(update={"app_mode": "full"})
        with patch("app.core.http_security.get_settings", return_value=settings):
            for path in (
                "/activities?page=1&limit=2",
                "/activities/filters",
                "/stories?page=1&limit=2",
                "/themes",
            ):
                await self.request("GET", path, "volunteer")
            for path in (
                "/me/profile",
                "/me/applications",
                "/me/favorites",
                "/me/story-likes",
                "/me/documents",
                "/notifications",
                "/notifications/summary",
            ):
                await self.request("GET", path, "volunteer")
            for path in (
                "/admin/metrics",
                "/admin/organizations",
                "/admin/activities/pending",
                "/admin/audit-logs",
                "/admin/stories",
                "/admin/stories/stats",
                "/admin/themes",
            ):
                await self.request("GET", path, "admin")

    async def test_real_sql_workflow_ownership_capacity_and_certificate_rollback(self):
        for name in ("owner", "other"):
            result = await self.request(
                "POST",
                "/organizer/organization",
                name,
                expected=201,
                json={
                    "name": "Test organization " + name,
                    "representative": "Test owner",
                    "category": "Community",
                },
            )
            await self.request(
                "POST",
                f"/admin/organizations/{result['data']['id']}/review",
                "admin",
                json={"decision": "approve"},
            )
        organization = (await self.request("GET", "/organizer/organization", "owner"))[
            "data"
        ]
        await self.request(
            "PATCH",
            "/organizer/organization",
            "owner",
            expected=409,
            json={"name": "Changed approved"},
        )

        payload = {
            "title": "Local volunteer test",
            "category": "Community",
            "publish": False,
            "event_date": str(date.today() + timedelta(days=2)),
            "event_time": "08:00-11:00",
            "city": "Test city",
            "location": "Test location",
            "capacity": 1,
            "verified_hours": 3,
        }
        draft = (
            await self.request(
                "POST", "/organizer/activities", "owner", expected=201, json=payload
            )
        )["data"]
        await self.request(
            "DELETE", f"/organizer/activities/{draft['id']}", "other", expected=404
        )
        await self.request("DELETE", f"/organizer/activities/{draft['id']}", "owner")
        await self.request(
            "GET", f"/organizer/activities/{draft['id']}", "owner", expected=404
        )

        pending = (
            await self.request(
                "POST",
                "/organizer/organization",
                "pending",
                expected=201,
                json={
                    "name": "Pending group",
                    "representative": "Pending owner",
                    "category": "Community",
                },
            )
        )["data"]
        edited = await self.request(
            "PATCH",
            "/organizer/organization",
            "pending",
            json={"description": "Changed description"},
        )
        self.assertEqual(edited["data"]["name"], "Pending group")
        await self.request("DELETE", "/organizer/organization", "pending")
        self.assertEqual(
            await self.admin.fetchval(
                "select role from public.profiles where id=$1", self.ids["pending"]
            ),
            "volunteer",
        )

        activity = (
            await self.request(
                "POST",
                "/organizer/activities",
                "owner",
                expected=201,
                json={**payload, "publish": True},
            )
        )["data"]
        await self.request(
            "POST",
            f"/admin/activities/{activity['id']}/review",
            "admin",
            json={"decision": "reject", "reason": "Resubmit test"},
        )
        resubmitted = await self.request(
            "PUT",
            f"/organizer/activities/{activity['id']}",
            "owner",
            json={**payload, "publish": True},
        )
        self.assertEqual(resubmitted["data"]["status"], "pending")
        await self.request(
            "POST",
            f"/admin/activities/{activity['id']}/review",
            "admin",
            json={"decision": "approve"},
        )
        await self.request(
            "DELETE", f"/organizer/activities/{activity['id']}", "owner", expected=409
        )

        first = (
            await self.request(
                "POST",
                f"/activities/{activity['id']}/apply",
                "volunteer",
                expected=201,
                json={},
            )
        )["data"]
        await self.request(
            "POST",
            f"/activities/{activity['id']}/apply",
            "volunteer",
            expected=409,
            json={},
        )
        await self.request(
            "PATCH",
            f"/me/applications/{first['id']}",
            "second",
            expected=404,
            json={"skills": "No access"},
        )
        await self.request(
            "PATCH",
            f"/me/applications/{first['id']}",
            "volunteer",
            json={"skills": "Teamwork"},
        )
        second = (
            await self.request(
                "POST",
                f"/activities/{activity['id']}/apply",
                "second",
                expected=201,
                json={},
            )
        )["data"]

        # Both requests use one fixed actor; real independent connections race for the final place.
        self.actor = "owner"
        responses = await asyncio.gather(
            *[
                self.client.post(
                    f"/api/v1/organizer/applications/{item['id']}/review",
                    json={"decision": "approve"},
                )
                for item in (first, second)
            ]
        )
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        winner = first if responses[0].status_code == 200 else second
        winner_actor = "volunteer" if winner["id"] == first["id"] else "second"
        self.assertEqual(
            await self.admin.fetchval(
                "select applied from public.activities where id=$1", activity["id"]
            ),
            1,
        )
        await self.request(
            "POST",
            f"/organizer/applications/{winner['id']}/checkin",
            "other",
            expected=404,
        )
        await self.request(
            "POST",
            f"/organizer/applications/{winner['id']}/checkin",
            "owner",
            expected=409,
        )
        await self.admin.execute(
            "update public.activities set event_date=$2 where id=$1",
            activity["id"],
            date.today(),
        )
        checked = await self.request(
            "POST", f"/organizer/applications/{winner['id']}/checkin", "owner"
        )
        code = checked["data"]["certificate_code"]
        self.assertEqual(
            await self.admin.fetchval(
                "select verified_hours from public.profiles where id=$1",
                self.ids[winner_actor],
            ),
            3,
        )
        certs = await self.request("GET", "/me/certificates", winner_actor)
        self.assertEqual(len(certs["data"]), 1)
        await self.request("GET", f"/certificates/verify/{code}", winner_actor)
        await self.request(
            "POST",
            f"/organizer/applications/{winner['id']}/checkin?checked_in=false",
            "owner",
        )
        self.assertEqual(
            await self.admin.fetchval(
                "select verified_hours from public.profiles where id=$1",
                self.ids[winner_actor],
            ),
            0,
        )
        self.assertFalse(
            await self.admin.fetchval(
                "select exists(select 1 from public.certificates where certificate_code=$1)",
                code,
            )
        )
        await self.request("DELETE", f"/me/applications/{winner['id']}", winner_actor)
        self.assertEqual(
            await self.admin.fetchval(
                "select applied from public.activities where id=$1", activity["id"]
            ),
            0,
        )
        with self.assertRaises(asyncpg.InsufficientPrivilegeError):
            await self.pool.execute("delete from public.audit_logs where false")
