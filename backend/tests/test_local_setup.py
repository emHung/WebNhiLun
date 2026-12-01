import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import setup_supabase as setup
import start_local as launcher

REF = 'a' * 20
PUBLIC = 'sb_publishable_test_fixture'
SECRET = 'sb_secret_test_fixture'
DSN = f'postgresql://volunteerhub_api:test%21%24%26@db.{REF}.supabase.co:5432/postgres'
KEYS = [{'type': 'publishable', 'api_key': PUBLIC}, {'type': 'secret', 'api_key': SECRET}]


class LocalSetupTests(unittest.TestCase):
    def make_root(self, root):
        for folder in ('backend', 'frontend'):
            (root / folder).mkdir()
        (root / 'backend/.env.example').write_text('# preserved\nAPP_MODE=simple\nAUTH_LOGIN_LIMIT=10\n', encoding='utf-8')
        (root / 'frontend/.env.example').write_text('NEXT_PUBLIC_API_BASE_URL=http://localhost:8000\n', encoding='utf-8')

    def test_keys_reject_masked_and_legacy(self):
        self.assertEqual(setup.select_keys(KEYS), (PUBLIC, SECRET))
        for rows in ([{'type': 'legacy', 'api_key': 'jwt'}], KEYS[:1], KEYS[:1] + [{'type': 'secret', 'api_key': 'sb_secret_***'}]):
            with self.assertRaises(setup.SetupError):
                setup.select_keys(rows)

    def test_dsn_requires_selected_project_restricted_role_and_session_port(self):
        self.assertEqual(setup.validate_dsn(DSN, REF), DSN)
        pooled = f'postgresql://volunteerhub_api.{REF}:test@aws-0-region.pooler.supabase.com:5432/postgres'
        self.assertEqual(setup.validate_dsn(pooled, REF), pooled)
        for dsn in (DSN.replace('volunteerhub_api:', 'postgres:'), DSN.replace(REF, 'b' * 20),
                    pooled.replace(':5432', ':6543'), DSN + '?sslmode=disable', DSN.replace('.supabase.co', '.evil.example')):
            with self.assertRaises(setup.SetupError):
                setup.validate_dsn(dsn, REF)

    def test_cli_output_and_failures_do_not_print_credentials(self):
        result = subprocess.CompletedProcess([], 0, '[{"api_key":"sb_secret_test_fixture"}]', '')
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch.object(setup.subprocess, 'run', return_value=result):
            self.assertEqual(setup.cli_json(['cli'], ['test'])[0]['api_key'], SECRET)
        self.assertNotIn(SECRET, out.getvalue())
        with patch.object(setup.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, SECRET, SECRET)):
            with self.assertRaises(setup.SetupError) as error:
                setup.cli_json(['cli'], ['test'])
        self.assertNotIn(SECRET, str(error.exception))

    def test_file_writes_preserve_settings_special_characters_and_are_repeatable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_root(root)
            value = "literal!&%=a'b\\c"
            updates = {'SUPABASE_DB_URL': DSN, 'SUPABASE_SECRET_KEY': value}
            setup.save_pair(root, updates, {'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY': PUBLIC})
            first = (root / 'backend/.env').read_bytes()
            setup.save_pair(root, updates, {'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY': PUBLIC})
            self.assertEqual(first, (root / 'backend/.env').read_bytes())
            values = dotenv_values(root / 'backend/.env', interpolate=False)
            self.assertEqual(values['SUPABASE_SECRET_KEY'], value)
            self.assertEqual(values['AUTH_LOGIN_LIMIT'], '10')
            self.assertIn('# preserved', first.decode())
            self.assertNotIn(value, (root / 'frontend/.env.local').read_text())
            self.assertFalse(list(root.rglob('.env-setup-*')))

    def test_second_file_failure_restores_original_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_root(root)
            setup.save_pair(root, {'KEEP': 'backend'}, {'KEEP': 'frontend'})
            paths = [root / 'backend/.env', root / 'frontend/.env.local']
            previous = [p.read_bytes() for p in paths]
            replace = os.replace
            calls = []
            def fail_second(source, target):
                calls.append(target)
                if len(calls) == 2:
                    raise OSError('fixture failure')
                return replace(source, target)
            with patch.object(setup.os, 'replace', side_effect=fail_second):
                with self.assertRaises(OSError):
                    setup.save_pair(root, {'NEW': 'value'}, {'NEW': 'value'})
            self.assertEqual([p.read_bytes() for p in paths], previous)
            self.assertFalse(list(root.rglob('.env-setup-*')))

    def test_failed_verification_never_saves(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_root(root)
            with patch.object(setup, 'login_and_list', return_value=(['cli'], [])), \
                 patch.object(setup, 'select_or_create_project', return_value=({'id': REF}, None, None)), \
                 patch.object(setup, 'cli_json', return_value=KEYS), \
                 patch.object(setup, 'private_input', side_effect=['test-password', DSN]), \
                 patch.object(setup, 'verify_connection', new=AsyncMock(side_effect=setup.SetupError('fixture failure'))), \
                 patch.object(setup, 'save_pair') as save, contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(setup.SetupError):
                    setup.configure(root)
                save.assert_not_called()
            self.assertFalse((root / 'backend/.env').exists())

    def test_successful_setup_saves_only_public_fields_to_frontend(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_root(root)
            out = io.StringIO()
            with patch.object(setup, 'login_and_list', return_value=(['cli'], [])), \
                 patch.object(setup, 'select_or_create_project', return_value=({'id': REF}, None, None)), \
                 patch.object(setup, 'cli_json', return_value=KEYS), \
                 patch.object(setup, 'private_input', return_value='test-password'), \
                 patch.object(setup, 'verify_connection', new=AsyncMock()), contextlib.redirect_stdout(out):
                setup.configure(root)
            self.assertFalse(launcher.needs_setup(root))
            self.assertNotIn(SECRET, out.getvalue())
            frontend = dotenv_values(root / 'frontend/.env.local')
            self.assertEqual(frontend['NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY'], PUBLIC)
            self.assertFalse(any('SECRET' in key or 'DB_URL' in key for key in frontend))
            launcher.read_config(root)

    def test_check_does_not_open_login_or_write_files(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(launcher, 'ROOT', Path(folder)), patch.object(sys, 'argv', ['start_local', '--check']), \
                 patch.object(launcher, 'configure') as configure, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(launcher.main(), 1)
                configure.assert_not_called()

    def test_inherited_secrets_are_removed_from_frontend_process(self):
        with patch.dict(os.environ, {'SUPABASE_SECRET_KEY': SECRET, 'SUPABASE_ACCESS_TOKEN': 'test-pat', 'NEXT_PUBLIC_OLD': 'stale'}):
            child = launcher.child_env({'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY': PUBLIC})
            self.assertNotIn('SUPABASE_SECRET_KEY', child)
            self.assertNotIn('SUPABASE_ACCESS_TOKEN', child)
            self.assertNotIn('NEXT_PUBLIC_OLD', child)

    def test_private_input_reads_non_empty(self):
        with patch.object(setup.os, 'isatty', return_value=True), patch('builtins.input', return_value='fixture-password') as prompt_input:
            self.assertEqual(setup.private_input('Password: '), 'fixture-password')
            prompt_input.assert_called_once()

    def test_project_creation_prompts_only_name_and_auto_configures(self):
        with patch.object(setup, 'select_organization', return_value='org-123'), \
             patch('builtins.input', return_value='test-proj'), \
             patch.object(setup, 'cli_json_raw', return_value={'id': REF}) as cli, \
             patch.object(setup, 'wait_for_project', return_value={'id': REF, 'region': 'ap-southeast-1'}) as wait, \
             patch.object(setup, 'bootstrap_new_database', return_value=('runtime-dsn', 'admin-dsn')) as boot, \
             contextlib.redirect_stdout(io.StringIO()):
            project, runtime_dsn, admin_dsn = setup.create_project(Path('.'), ['cli'])
        self.assertEqual(project['id'], REF)
        self.assertEqual(runtime_dsn, 'runtime-dsn')
        self.assertEqual(admin_dsn, 'admin-dsn')
        self.assertIn('--yes', cli.call_args[0][1])
        self.assertIn('ap-southeast-1', cli.call_args[0][1])
        wait.assert_called_once()
        boot.assert_called_once()

    def test_env_template_has_only_placeholders(self):
        template = Path(__file__).resolve().parents[1] / '.env.example'
        values = dotenv_values(template, interpolate=False)
        self.assertIn('your-project-ref', values['SUPABASE_URL'])
        self.assertIn('replace_me', values['SUPABASE_DB_URL'])
        self.assertFalse(values.get('SUPABASE_SECRET_KEY'))
        self.assertFalse(values.get('SECURITY_HASH_KEY'))
        self.assertEqual(values.get('DEMO_LOGIN_ENABLED'), 'false')
