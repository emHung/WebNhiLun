import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import local_runtime as runtime


class LocalRuntimeTests(unittest.TestCase):
    def make_runtime(self):
        service = runtime.LocalRuntime(8100, 3100, Mock())
        service.dashboard.stream = io.StringIO()
        service.dashboard.interactive = False
        return service

    def test_output_only_extracts_funnel_url_and_never_echoes_private_logs(self):
        service = self.make_runtime()
        process = Mock(
            stdout=io.StringIO(
                "token=private-fixture\nTeacher API: https://device.fixture.ts.net:8443/docs\n"
            )
        )
        service.drain_output("tunnel", process)
        self.assertEqual(
            service.services["tunnel"].url, "https://device.fixture.ts.net:8443/docs"
        )
        self.assertTrue(service.public_ready.is_set())
        self.assertNotIn("private-fixture", service.dashboard.stream.getvalue())
        self.assertTrue(process.stdout.closed)

    def test_table_contains_all_services_and_does_not_repeat_unchanged_output(self):
        service = self.make_runtime()
        service.dashboard.render()
        before = service.dashboard.stream.getvalue()
        service.dashboard.render()
        self.assertEqual(before, service.dashboard.stream.getvalue())
        for label in (
            "FastAPI",
            "Next.js",
            "Supabase DB",
            "Tailscale Funnel",
            "Ctrl+C",
        ):
            self.assertIn(label, before)

    def test_narrow_table_keeps_full_public_url_below_without_breaking_borders(self):
        import os

        service = self.make_runtime()
        url = "https://device-with-a-long-name.fixture.ts.net/docs"
        with patch.object(
            runtime.shutil, "get_terminal_size", return_value=os.terminal_size((80, 25))
        ):
            service.dashboard.update("tunnel", "Cong khai HTTPS", url)
        text = service.dashboard.stream.getvalue()
        self.assertIn(url, text)
        self.assertTrue(
            all(
                len(line) <= 80
                for line in text.splitlines()
                if line.startswith(("|", "+"))
            )
        )

    def test_child_failure_is_visible_and_close_stops_remaining_children(self):
        service = self.make_runtime()
        api, web = Mock(), Mock()
        api.poll.return_value = None
        web.poll.return_value = 7
        service.started = [("api", api), ("web", web)]
        with patch.object(runtime.httpx, "Client", return_value=MagicMock()):
            self.assertEqual(service.monitor(), 1)
        service.close()
        self.assertEqual(
            [call.args[0] for call in service.stop_process.call_args_list], [web, api]
        )
        self.assertIn(
            "Next.js dung bat ngo (ma 7)", service.dashboard.stream.getvalue()
        )

    def test_ctrl_c_returns_clean_exit(self):
        service = self.make_runtime()
        with patch.object(runtime.httpx, "Client", side_effect=KeyboardInterrupt):
            self.assertEqual(service.monitor(), 0)

    def test_database_disconnection_is_displayed_without_printing_response(self):
        service = self.make_runtime()
        service.services["api"].process = Mock()
        client = MagicMock()
        client.__enter__.return_value = client
        client.get.return_value = Mock(
            status_code=503, json=lambda: {"detail": "private-db-fixture"}
        )
        with patch.object(runtime.httpx, "Client", return_value=client), patch.object(
            runtime.time, "sleep", side_effect=KeyboardInterrupt
        ):
            self.assertEqual(service.monitor(), 0)
        self.assertEqual(service.services["db"].state, "Mat ket noi")
        self.assertNotIn("private-db-fixture", service.dashboard.stream.getvalue())

    def test_funnel_without_published_url_is_not_reported_ready(self):
        service = self.make_runtime()
        service.services["tunnel"].process = Mock(poll=lambda: 1)
        with self.assertRaises(ValueError):
            service.wait_for_public(1)
        self.assertFalse(service.public_ready.is_set())
