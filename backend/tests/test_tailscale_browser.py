import io
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import tailscale_browser as browser


class TailscaleBrowserTests(unittest.TestCase):
    def test_login_timeout_stops_its_child_without_starting_other_services(self):
        process = Mock(stdout=io.StringIO(""))
        process.poll.return_value = None
        with patch.object(
            browser.subprocess,
            "run",
            return_value=Mock(stdout='{"BackendState":"NeedsLogin"}'),
        ), patch.object(
            browser.subprocess, "Popen", return_value=process
        ), patch.object(
            browser.time, "monotonic", side_effect=[0, 2]
        ):
            with self.assertRaisesRegex(RuntimeError, "Timed out"):
                browser.ensure_connected("fixture", {}, 1)
            process.terminate.assert_called_once()

    def test_daemon_timeout_is_reported_without_raw_exception(self):
        with patch.object(
            browser.subprocess,
            "run",
            side_effect=browser.subprocess.TimeoutExpired("private-fixture", 15),
        ):
            with self.assertRaisesRegex(RuntimeError, "did not respond"):
                browser.ensure_connected("fixture", {})

    def test_trusted_setup_links_open_once_without_printing_url(self):
        opened = set()
        url = "https://login.tailscale.com/a/private-fixture"
        with patch.object(
            browser.webbrowser, "open", return_value=True
        ) as launch, patch("builtins.print") as output:
            self.assertTrue(browser.open_setup_url(url, opened))
            self.assertTrue(browser.open_setup_url(url, opened))
            launch.assert_called_once_with(url)
            self.assertNotIn("private-fixture", str(output.call_args_list))

    def test_untrusted_links_never_open(self):
        with patch.object(browser.webbrowser, "open") as launch:
            for url in (
                "http://login.tailscale.com/a/test",
                "https://evil.test/a/test",
                "https://login.tailscale.com.evil.test/a/test",
                "https://login.tailscale.com@evil.test/a/test",
                "https://login.tailscale.com:444/a/test",
                "https://login.tailscale.com:invalid/a/test",
                "https://login.tailscale.com/not-setup",
            ):
                self.assertFalse(browser.open_setup_url(url, set()))
            launch.assert_not_called()

    def test_connected_does_not_login_or_open_browser(self):
        with patch.object(
            browser.subprocess,
            "run",
            return_value=Mock(stdout='{"BackendState":"Running"}'),
        ), patch.object(browser.subprocess, "Popen") as spawn:
            browser.ensure_connected("fixture", {})
            spawn.assert_not_called()

    def test_login_opens_browser_waits_and_reaps_own_child(self):
        results = [
            Mock(stdout='{"BackendState":"NeedsLogin"}'),
            Mock(
                stdout='{"BackendState":"NeedsLogin","AuthURL":"https://login.tailscale.com/a/test"}'
            ),
            Mock(stdout='{"BackendState":"Running"}'),
        ]
        process = Mock(stdout=io.StringIO(""))
        process.poll.return_value = None
        with patch.object(browser.subprocess, "run", side_effect=results), patch.object(
            browser.subprocess, "Popen", return_value=process
        ) as spawn, patch.object(
            browser.webbrowser, "open", return_value=True
        ) as launch, patch.object(
            browser.time, "sleep"
        ):
            browser.ensure_connected("fixture", {}, 60)
            self.assertEqual(
                spawn.call_args.args[0], ["fixture", "login", "--timeout=60s"]
            )
            launch.assert_called_once()
            process.terminate.assert_called_once()

    def test_bad_daemon_response_fails_without_login(self):
        with patch.object(
            browser.subprocess, "run", return_value=Mock(stdout="private failure")
        ), patch.object(browser.subprocess, "Popen") as spawn:
            with self.assertRaises(RuntimeError):
                browser.ensure_connected("fixture", {})
            spawn.assert_not_called()

    def test_funnel_enable_link_opens_without_changing_permissions_in_code(self):
        with patch.object(browser.webbrowser, "open", return_value=True) as launch:
            self.assertTrue(
                browser.open_setup_url(
                    "https://login.tailscale.com/f/funnel?fixture=1", set()
                )
            )
            launch.assert_called_once()

    def test_cancelled_login_reaps_only_its_process(self):
        process = Mock(stdout=io.StringIO(""))
        process.poll.return_value = 1
        with patch.object(
            browser.subprocess,
            "run",
            return_value=Mock(stdout='{"BackendState":"NeedsLogin"}'),
        ), patch.object(browser.subprocess, "Popen", return_value=process):
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                browser.ensure_connected("fixture", {}, 30)
            process.terminate.assert_not_called()
