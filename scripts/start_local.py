"""Read local environment files without evaluating them as shell commands."""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from urllib.parse import urlsplit

from dotenv import dotenv_values
from setup_supabase import SetupError, configure

ROOT = Path(__file__).resolve().parents[1]


def needs_setup(root):
    fields = [('backend/.env', ('SUPABASE_URL', 'SUPABASE_PUBLISHABLE_KEY', 'SUPABASE_SECRET_KEY', 'SUPABASE_DB_URL')),
              ('frontend/.env.local', ('NEXT_PUBLIC_SUPABASE_URL', 'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY'))]
    for relative, keys in fields:
        values = dotenv_values(root / relative, interpolate=False)
        for key in keys:
            value = values.get(key) or ''
            if not value or any(marker in value for marker in ('replace_me', 'your-project-ref', 'placeholder')):
                return True
    return False


def read_config(root):
    paths = [root / 'backend/.env', root / 'frontend/.env.local']
    for path in paths:
        if not path.is_file():
            raise ValueError(f'Missing {path.relative_to(root)}; use its .env.example.')
    backend, frontend = [dict(dotenv_values(p, interpolate=False, encoding='utf-8-sig')) for p in paths]
    required = [(backend, ['SUPABASE_URL', 'SUPABASE_PUBLISHABLE_KEY', 'SUPABASE_SECRET_KEY', 'SUPABASE_DB_URL']),
                (frontend, ['NEXT_PUBLIC_SUPABASE_URL', 'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY'])]
    for values, keys in required:
        for key in keys:
            if not values.get(key) or 'replace_me' in values[key] or 'your-project-ref' in values[key]:
                raise ValueError(f'Missing or placeholder field: {key}')
    for key in frontend:
        if any(word in key.upper() for word in ('SECRET', 'PASSWORD', 'SERVICE_ROLE', 'DB_URL')):
            raise ValueError(f'Private field must not be in frontend/.env.local: {key}')
    if backend['SUPABASE_URL'].rstrip('/') != frontend['NEXT_PUBLIC_SUPABASE_URL'].rstrip('/'):
        raise ValueError('Backend and frontend Supabase URLs do not match.')
    if backend['SUPABASE_PUBLISHABLE_KEY'] != frontend['NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY']:
        raise ValueError('Backend and frontend publishable keys do not match.')
    if backend.get('APP_MODE', 'simple') != frontend.get('NEXT_PUBLIC_APP_MODE', 'simple'):
        raise ValueError('APP_MODE and NEXT_PUBLIC_APP_MODE do not match.')
    api = urlsplit(frontend.get('API_INTERNAL_URL') or frontend.get('NEXT_PUBLIC_API_BASE_URL') or 'http://localhost:8000')
    origin = urlsplit((backend.get('FRONTEND_ORIGINS') or 'http://localhost:3000').split(',')[0].strip())
    if any(url.hostname not in ('localhost', '127.0.0.1') or url.scheme != 'http' for url in (api, origin)):
        raise ValueError('Local launcher requires HTTP localhost URLs for API and first FRONTEND_ORIGINS entry.')
    if backend.get('APP_ENV', 'development') == 'production':
        raise ValueError('Use a production deployment to run APP_ENV=production.')
    return backend, frontend, api.port or 80, origin.port or 80


def child_env(values):
    environment = {key: value for key, value in os.environ.items()
                   if not key.upper().startswith(('SUPABASE_', 'NEXT_PUBLIC_', 'DEMO_', 'SECURITY_', 'PG', 'APP_', 'API_INTERNAL_URL', 'FRONTEND_ORIGINS'))}
    environment.update({key: value for key, value in values.items() if value is not None})
    return environment


def main():
    parser = argparse.ArgumentParser(description='Start local services using separate environment files.')
    parser.add_argument('--check', action='store_true', help='Validate only; do not start services.')
    parser.add_argument('--setup', action='store_true', help='Configure Supabase, then start services.')
    parser.add_argument('--setup-only', action='store_true', help='Configure and verify Supabase without starting services.')
    args = parser.parse_args()
    if args.check and (args.setup or args.setup_only):
        parser.error('--check cannot be combined with setup options.')
    try:
        if args.setup or args.setup_only or (not args.check and needs_setup(ROOT)):
            configure(ROOT)
        if args.setup_only:
            return 0
        backend, frontend, api_port, web_port = read_config(ROOT)
        npm = shutil.which('npm.cmd')
        if not npm or not (ROOT / 'frontend/node_modules/next').is_dir():
            raise ValueError('Install Node.js and run npm ci in frontend first.')
        print('Environment fields checked. No secret values displayed.')
        if args.check:
            return 0
        if api_port == web_port:
            raise ValueError('Backend and frontend ports must differ.')
        for port in (api_port, web_port):
            with socket.socket() as probe:
                try:
                    probe.bind(('127.0.0.1', port))
                except OSError:
                    raise ValueError(f'Port {port} is already in use. Stop the existing local service first.') from None
        backend_process = subprocess.Popen(
            [sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(api_port), '--no-access-log'],
            cwd=ROOT / 'backend', env=child_env(backend), creationflags=subprocess.CREATE_NEW_CONSOLE)
        try:
            subprocess.Popen([npm, 'run', 'dev', '--', '--hostname', '127.0.0.1', '--port', str(web_port)],
                             cwd=ROOT / 'frontend', env=child_env(frontend), creationflags=subprocess.CREATE_NEW_CONSOLE)
        except OSError:
            backend_process.terminate()
            raise
        print(f'Started local services. Open http://localhost:{web_port}')
        print('Close each service window or press Ctrl+C there to stop it.')
        return 0
    except SetupError as error:
        print(str(error))
        return 1
    except (KeyboardInterrupt, EOFError):
        print('\nSetup cancelled. No services started.')
        return 1
    except (ValueError, OSError):
        print('Startup failed. Check configuration, dependencies and ports. Raw error hidden to protect credentials.')
        print('Chạy start.bat --check để kiểm tra cấu hình mà không khởi động dịch vụ.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
