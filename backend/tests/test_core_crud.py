from datetime import date, timedelta
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas import OrganizationUpdate, ApplicationUpdate
from app.services import organizations_service as organizations
from app.services import activities_service as activities
from app.services import applications_service as applications
from app.repositories import organizations_repository as organization_queries


class Context:
    def __init__(self, value):
        self.value = value

    async def __aenter__(self):
        return self.value

    async def __aexit__(self, *args):
        return False


class Pool:
    def __init__(self):
        self.conn = SimpleNamespace(transaction=lambda **kwargs: Context(None))

    def acquire(self):
        return Context(self.conn)


class CoreCrudTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user = SimpleNamespace(
            id=uuid4(), role="organizer", name="Test", email="test@example.invalid"
        )
        self.db = Pool()

    async def test_organization_patch_returns_to_pending_and_keeps_omitted_fields(self):
        row = {
            "id": "ORG-TEST",
            "owner_id": self.user.id,
            "status": "rejected",
            "name": "Before",
            "representative": "Owner",
            "category": "Community",
            "description": "Retain",
        }
        updated = {**row, "name": "After", "status": "pending", "verified": False}
        with patch.object(
            organizations.repository,
            "lock_owned_organization",
            new=AsyncMock(return_value=row),
        ), patch.object(
            organizations.repository,
            "replace_pending_organization",
            new=AsyncMock(return_value=updated),
        ) as update, patch.object(
            organizations, "write_audit", new=AsyncMock()
        ):
            result = await organizations.update_organization(
                OrganizationUpdate(name="After"), None, self.user, self.db
            )
            self.assertEqual(result["data"]["status"], "pending")
            self.assertEqual(update.call_args.kwargs["description"], "Retain")
            self.assertIs(update.call_args.args[0], self.db.conn)

    async def test_organization_patch_blocks_other_owner_and_approved_state(self):
        for row, status in ((None, 404), ({"status": "approved"}, 409)):
            with patch.object(
                organizations.repository,
                "lock_owned_organization",
                new=AsyncMock(return_value=row),
            ), patch.object(
                organizations.repository,
                "replace_pending_organization",
                new=AsyncMock(),
            ) as update:
                with self.assertRaises(HTTPException) as error:
                    await organizations.update_organization(
                        OrganizationUpdate(name="After"), None, self.user, self.db
                    )
                self.assertEqual(error.exception.status_code, status)
                update.assert_not_called()

    async def test_withdraw_organization_requires_no_history_and_restores_role(self):
        row = {"id": "ORG-TEST", "status": "pending"}
        for history in (True, False):
            with patch.object(
                organizations.repository,
                "lock_owned_organization",
                new=AsyncMock(return_value=row),
            ), patch.object(
                organizations.repository,
                "has_activities",
                new=AsyncMock(return_value=history),
            ), patch.object(
                organizations.repository, "delete_organization", new=AsyncMock()
            ) as delete, patch.object(
                organizations.repository, "restore_volunteer_role", new=AsyncMock()
            ) as restore, patch.object(
                organizations, "write_audit", new=AsyncMock()
            ):
                if history:
                    with self.assertRaises(HTTPException):
                        await organizations.withdraw_organization(
                            None, self.user, self.db
                        )
                    delete.assert_not_called()
                else:
                    result = await organizations.withdraw_organization(
                        None, self.user, self.db
                    )
                    self.assertTrue(result["data"]["withdrawn"])
                    restore.assert_awaited_once_with(self.db.conn, self.user.id)

    async def test_delete_activity_blocks_published_history_and_wrong_owner(self):
        cases = [
            (None, False, 404),
            ({"status": "recruiting"}, False, 409),
            ({"status": "draft"}, True, 409),
        ]
        for row, history, status in cases:
            with patch.object(
                activities.repository,
                "lock_owned_activity",
                new=AsyncMock(return_value=row),
            ), patch.object(
                activities.repository,
                "has_activity_history",
                new=AsyncMock(return_value=history),
            ), patch.object(
                activities.repository, "delete_owned_draft", new=AsyncMock()
            ) as delete:
                with self.assertRaises(HTTPException) as error:
                    await activities.delete_activity_draft(
                        "ACT-TEST", None, self.user, self.db
                    )
                self.assertEqual(error.exception.status_code, status)
                delete.assert_not_called()

    async def test_delete_draft_uses_same_transaction_and_audits(self):
        with patch.object(
            activities.repository,
            "lock_owned_activity",
            new=AsyncMock(return_value={"status": "draft"}),
        ), patch.object(
            activities.repository,
            "has_activity_history",
            new=AsyncMock(return_value=False),
        ), patch.object(
            activities.repository, "delete_owned_draft", new=AsyncMock()
        ) as delete, patch.object(
            activities, "write_audit", new=AsyncMock()
        ) as audit:
            result = await activities.delete_activity_draft(
                "ACT-TEST", None, self.user, self.db
            )
            self.assertTrue(result["data"]["deleted"])
            delete.assert_awaited_once_with(self.db.conn, "ACT-TEST")
            self.assertIs(audit.call_args.args[0], self.db.conn)

    async def test_application_patch_preserves_fields_and_blocks_processed_records(
        self,
    ):
        row = {
            "status": "pending",
            "checkin_status": "not_yet",
            "is_historical": False,
            "activity_status": "recruiting",
            "activity_date": date.today() + timedelta(days=10),
            "deadline_date": None,
            "shift": "Morning",
            "experience": "Retain",
            "skills": "Old",
        }
        for state in ("pending", "approved", "cancelled"):
            with patch.object(
                applications.repository,
                "lock_owned_application",
                new=AsyncMock(return_value={**row, "status": state}),
            ), patch.object(
                applications.repository,
                "update_pending_application",
                new=AsyncMock(return_value={"id": "APP-TEST"}),
            ) as update, patch.object(
                applications, "write_audit", new=AsyncMock()
            ):
                if state != "pending":
                    with self.assertRaises(HTTPException):
                        await applications.update_application(
                            "APP-TEST",
                            ApplicationUpdate(skills="New"),
                            None,
                            self.user,
                            self.db,
                        )
                    update.assert_not_called()
                else:
                    await applications.update_application(
                        "APP-TEST",
                        ApplicationUpdate(skills="New"),
                        None,
                        self.user,
                        self.db,
                    )
                    self.assertEqual(
                        update.call_args.kwargs,
                        {"shift": "Morning", "experience": "Retain", "skills": "New"},
                    )

    async def test_pending_organization_cannot_review_or_checkin(self):
        with patch.object(
            applications.repository,
            "organization_status",
            new=AsyncMock(return_value="pending"),
        ):
            from app.schemas import ReviewInput

            for action in (
                applications.review_application(
                    "APP-TEST",
                    ReviewInput(decision="approve"),
                    None,
                    self.user,
                    self.db,
                ),
                applications.checkin_application(
                    "APP-TEST", None, True, self.user, self.db
                ),
            ):
                with self.assertRaises(HTTPException) as error:
                    await action
                self.assertEqual(error.exception.status_code, 403)

    async def test_repository_binds_untrusted_values(self):
        malicious = "Name'; delete from public.profiles; --"
        conn = SimpleNamespace(fetchrow=AsyncMock(return_value={}))
        await organization_queries.replace_pending_organization(
            conn, "ORG-TEST", malicious, "Owner", "Category", None
        )
        query, *params = conn.fetchrow.call_args.args
        self.assertNotIn(malicious, query)
        self.assertIn(malicious, params)

    def test_patch_inputs_reject_role_status_empty_and_null_required_fields(self):
        for model in (OrganizationUpdate, ApplicationUpdate):
            for payload in ({}, {"role": "admin"}, {"status": "approved"}):
                with self.assertRaises(ValidationError):
                    model.model_validate(payload)
        for payload in ({"name": None}, {"name": "  "}):
            with self.assertRaises(ValidationError):
                OrganizationUpdate.model_validate(payload)
