"""Interactive local setup. CLI credentials stay in the CLI credential store."""
import asyncio
import getpass
import io
import os
from pathlib import Path
import re
import secrets
import shutil
import ssl
import subprocess
import tempfile
from urllib.parse import quote, unquote, urlsplit

import asyncpg
from dotenv import dotenv_values
from dotenv.parser import parse_stream
import httpx

CLI_PACKAGE = 'supabase@3.4.0'
CLI_TIMEOUT = 60
LOGIN_TIMEOUT = 300
NETWORK_TIMEOUT = 15


class SetupError(Exception):
    pass


def cli_environment():
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith(('SUPABASE_', 'NEXT_PUBLIC_', 'DEBUG', 'NODE_DEBUG'))}


def cli_json_raw(command, args, timeout=CLI_TIMEOUT):
    import json
    try:
        result = subprocess.run(command + args + ['--output', 'json'], env=cli_environment(),
                                capture_output=True, text=True, encoding='utf-8', timeout=timeout)
        if result.returncode:
            raise SetupError('Supabase CLI request failed. Check login, permissions and network; raw output is hidden.')
        return json.loads(result.stdout)
    except SetupError:
        raise
    except (ValueError, OSError, subprocess.TimeoutExpired):
        raise SetupError('Không đọc được phản hồi từ Supabase CLI.') from None


def cli_json(command, args):
    data = cli_json_raw(command, args)
    if isinstance(data, dict):
        for key in ('data', 'result', 'projects', 'api_keys', 'organizations'):
            if key in data:
                data = data[key]
                break
    if not isinstance(data, list):
        raise SetupError('Không đọc được dữ liệu danh sách từ Supabase CLI.')
    return data


def login_and_list():
    npx = shutil.which('npx.cmd') or shutil.which('npx')
    if not npx:
        raise SetupError('Vui lòng cài Node.js (kèm npx) trước khi cấu hình Supabase.')
    command = [npx, '--yes', CLI_PACKAGE]
    try:
        return command, cli_json(command, ['projects', 'list'])
    except SetupError:
        print('Supabase CLI sẽ mở trình duyệt để bạn đăng nhập và cấp quyền.')
        print('Cần cấp quyền đọc project và API keys (bao gồm secret key).')
        print('Phiên đăng nhập do CLI tự quản lý, không lưu vào file env dự án.')
        print('Nhấn Enter khi được hỏi để mở trình duyệt và hoàn tất đăng nhập.')
        try:
            result = subprocess.run(command + ['login'], env=cli_environment(), timeout=LOGIN_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired):
            raise SetupError('Đăng nhập quá hạn hoặc không thể khởi chạy. Vui lòng thử lại.') from None
        if result.returncode:
            raise SetupError('Chưa hoàn tất đăng nhập Supabase.')
        return command, cli_json(command, ['projects', 'list'])


def create_project(root, command):
    import webbrowser
    print('Create the project in Supabase Dashboard, where you can review pricing and choose its configuration.')
    webbrowser.open('https://supabase.com/dashboard/new')
    raise SetupError('After creating and preparing the project, rerun setup and choose it from the list. No project or database was created by this script.')


def select_or_create_project(root, command, projects):
    valid = [p for p in projects if isinstance(p, dict) and
             re.fullmatch(r'[a-z0-9]{20}', p.get('id', p.get('ref', '')))]
    if not valid:
        raise SetupError('No existing projects. Create and prepare a project in Supabase Dashboard, review its cost, then rerun setup.')
    print('0. + Tạo project Supabase mới')
    for index, project in enumerate(valid, 1):
        name = re.sub(r'[\x00-\x1f\x7f]', '', str(project.get('name', 'Project')))
        print(f"{index}. {name} ({project.get('id', project.get('ref'))})")
    while True:
        selected = input('Chọn số thứ tự project (0 để tạo mới, Enter để hủy): ').strip()
        if not selected:
            raise SetupError('Đã hủy cấu hình; giữ nguyên các file hiện tại.')
        if selected == '0':
            return create_project(root, command)
        if selected.isdigit() and 1 <= int(selected) <= len(valid):
            return valid[int(selected) - 1], None, None
        print('Vui lòng chọn một số trong danh sách.')


def select_keys(rows):
    publishable = secret = None
    for row in rows:
        if not isinstance(row, dict):
            continue
        value = row.get('api_key') or row.get('key') or ''
        if row.get('type') == 'publishable' and re.fullmatch(r'sb_publishable_[A-Za-z0-9_-]+', value):
            publishable = value
        elif row.get('type') == 'secret' and re.fullmatch(r'sb_secret_[A-Za-z0-9_-]+', value):
            secret = value
    if not publishable or not secret:
        raise SetupError('Thiếu publishable/secret key. Hãy bật trong Dashboard và cấp quyền đọc API Key Secrets.')
    return publishable, secret


def private_input(prompt):
    if not os.isatty(0):
        raise SetupError('Hãy chạy start.bat trong terminal tương tác để nhập thông tin.')
    value = getpass.getpass(prompt)
    if not value:
        raise SetupError('Đã hủy cấu hình; giá trị nhập vào bị trống.')
    return value


def normalize_dsn(raw_dsn, ref, entered_password=None):
    cleaned = raw_dsn.strip()
    if '[YOUR-DATABASE-PASSWORD]' in cleaned:
        if not entered_password:
            raise SetupError('URI còn [YOUR-DATABASE-PASSWORD] nhưng chưa có mật khẩu đã nhập để thay thế.')
        cleaned = cleaned.replace('[YOUR-DATABASE-PASSWORD]', quote(entered_password, safe=''))
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        raise SetupError('URI không đúng định dạng URL.') from None
    hostname = parsed.hostname or ''
    port = parsed.port or 5432
    raw_password = parsed.password
    if raw_password:
        encoded_password = quote(unquote(raw_password), safe='')
    elif entered_password:
        encoded_password = quote(entered_password, safe='')
    else:
        raise SetupError('URI thiếu mật khẩu kết nối.')
    if hostname.endswith('.pooler.supabase.com'):
        username = f'volunteerhub_api.{ref}'
    elif hostname == f'db.{ref}.supabase.co':
        username = 'volunteerhub_api'
    else:
        return cleaned
    return f'postgresql://{username}:{encoded_password}@{hostname}:{port}/postgres'


def validate_dsn(dsn, ref):
    try:
        parsed = urlsplit(dsn)
    except ValueError:
        raise SetupError('URI không đúng định dạng URL (lưu ý bỏ dấu [] ở phần mật khẩu).') from None
    direct = parsed.hostname == f'db.{ref}.supabase.co' and unquote(parsed.username or '') == 'volunteerhub_api'
    pooled = (parsed.hostname or '').endswith('.pooler.supabase.com') and unquote(parsed.username or '') == f'volunteerhub_api.{ref}'
    if (parsed.scheme not in ('postgres', 'postgresql') or not (direct or pooled)
            or not parsed.password or parsed.path != '/postgres' or parsed.query or parsed.fragment
            or (parsed.port or 5432) != 5432):
        raise SetupError('Hãy dùng URI kết nối trực tiếp hoặc Session pooler cho đúng project và tài khoản volunteerhub_api (không kèm query params).')
    return dsn


async def verify_connection(root, values):
    try:
        async with httpx.AsyncClient(timeout=NETWORK_TIMEOUT, follow_redirects=False) as client:
            response = await client.get(values['SUPABASE_URL'] + '/auth/v1/settings',
                                        headers={'apikey': values['SUPABASE_PUBLISHABLE_KEY']})
            if response.status_code != 200:
                raise SetupError('Kiểm tra Supabase Auth thất bại. Kiểm tra trạng thái project và API key.')
        ca = Path(values.get('SUPABASE_DB_CA_FILE') or root / 'backend/certs/supabase-ca.crt')
        if not ca.is_absolute():
            ca = root / 'backend' / ca
        context = ssl.create_default_context(cafile=ca)
        context.verify_flags &= ~ssl.VERIFY_X509_STRICT
        conn = await asyncpg.connect(values['SUPABASE_DB_URL'], ssl=context, timeout=NETWORK_TIMEOUT,
                                     command_timeout=NETWORK_TIMEOUT)
        try:
            row = await conn.fetchrow('select current_user as name, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole from pg_roles where rolname=current_user')
            if not row or row['name'] != 'volunteerhub_api' or any(row[k] for k in ('rolsuper', 'rolbypassrls', 'rolcreatedb', 'rolcreaterole')):
                raise SetupError('Tài khoản DB không phải là tài khoản giới hạn quyền volunteerhub_api.')
            await conn.fetchval('select count(*) from (select id from public.activities limit 1) as available')
        finally:
            await conn.close()
    except SetupError:
        raise
    except asyncpg.InvalidPasswordError:
        raise SetupError('Sai mật khẩu của tài khoản volunteerhub_api (khác mật khẩu postgres admin). Chưa ghi file env.') from None
    except Exception:
        raise SetupError('Kiểm tra kết nối/schema thất bại. Kiểm tra mật khẩu DB, role volunteerhub_api, migrations và mạng. Chưa ghi file env.') from None


def updated_env(path, example, updates):
    source = path if path.exists() else example
    content = source.read_text(encoding='utf-8-sig')
    def encoded(key, value):
        escaped = str(value).replace('\\', '\\\\').replace("'", "\\'")
        return f"{key}='{escaped}'\n"
    lines, written = [], set()
    for binding in parse_stream(io.StringIO(content)):
        if binding.error:
            raise SetupError('Existing env file has invalid syntax; fix it before setup.')
        if binding.key in updates:
            lines.append(encoded(binding.key, updates[binding.key]))
            written.add(binding.key)
        else:
            lines.append(binding.original.string)
    content = ''.join(lines)
    if content and not content.endswith('\n'):
        content += '\n'
    content += ''.join(encoded(key, value) for key, value in updates.items() if key not in written)
    # Write only after restricting the temporary file; no shell evaluation.
    descriptor, temporary = tempfile.mkstemp(prefix='.env-setup-', dir=path.parent)
    try:
        if os.name == 'nt':
            account = os.environ.get('USERDOMAIN', '') + '\\' + getpass.getuser()
            result = subprocess.run(['icacls', temporary, '/inheritance:r', '/grant:r', account + ':(F)'],
                                    capture_output=True, timeout=NETWORK_TIMEOUT)
            if result.returncode:
                raise SetupError('Could not restrict env file permissions. Existing files unchanged.')
        else:
            os.chmod(temporary, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as output:
            descriptor = None
            output.write(content)
        return Path(temporary)
    except BaseException:
        if descriptor is not None:
            os.close(descriptor)
        Path(temporary).unlink(missing_ok=True)
        raise


def save_pair(root, backend, frontend):
    paths = [root / 'backend/.env', root / 'frontend/.env.local']
    examples = [root / 'backend/.env.example', root / 'frontend/.env.example']
    old = [p.read_bytes() if p.exists() else None for p in paths]
    staged = []
    try:
        for path, example, updates in zip(paths, examples, (backend, frontend)):
            staged.append(updated_env(path, example, updates))
        for temporary, target in zip(staged, paths):
            os.replace(temporary, target)
    except BaseException:
        for target, previous in zip(paths, old):
            if previous is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(previous)
        raise
    finally:
        for temporary in staged:
            temporary.unlink(missing_ok=True)


def configure(root):
    current = dict(dotenv_values(root / 'backend/.env', interpolate=False))
    if current.get('APP_ENV') == 'production':
        raise SetupError('Trình hướng dẫn này chỉ dùng cho môi trường local, không dùng cho production.')
    front_current = dotenv_values(root / 'frontend/.env.local', interpolate=False)
    if any(any(word in key.upper() for word in ('SECRET', 'PASSWORD', 'SERVICE_ROLE', 'DB_URL')) for key in front_current):
        raise SetupError('Hãy xóa các biến bí mật khỏi frontend/.env.local trước khi cấu hình.')
    command, projects = login_and_list()
    project, runtime_dsn, admin_dsn = select_or_create_project(root, command, projects)
    ref = project.get('id', project.get('ref'))
    publishable, secret = select_keys(cli_json(command, ['projects', 'api-keys', f'--remote={ref}', '--reveal']))
    previous_url = current.get('SUPABASE_URL', '').rstrip('/')
    url = f'https://{ref}.supabase.co'
    if previous_url and 'your-project-ref' not in previous_url and previous_url != url:
        raise SetupError('Đã cấu hình một project khác trước đó. Giữ nguyên file env hiện tại.')
    dsn = runtime_dsn or current.get('SUPABASE_DB_URL') or ''
    password = None
    try:
        validate_dsn(dsn, ref)
    except (ValueError, SetupError):
        print('Backend yêu cầu dùng tài khoản DB giới hạn quyền volunteerhub_api (không dùng tài khoản admin postgres).')
        password = private_input('Mật khẩu của volunteerhub_api: ')
        dsn = f'postgresql://volunteerhub_api:{quote(password, safe="")}@db.{ref}.supabase.co:5432/postgres'
    values = {**current, 'SUPABASE_URL': url, 'SUPABASE_PUBLISHABLE_KEY': publishable,
              'SUPABASE_SECRET_KEY': secret, 'SUPABASE_JWKS_URL': url + '/auth/v1/.well-known/jwks.json',
              'SUPABASE_DB_URL': dsn}
    try:
        asyncio.run(verify_connection(root, values))
    except SetupError:
        print('Không xác minh được kết nối trực tiếp. Hãy copy nguyên chuỗi Session pooler từ mục Connect trên Dashboard dán vào đây (script sẽ tự điền user volunteerhub_api và mật khẩu bạn vừa nhập).')
        raw_dsn = private_input('URI Session pooler (Ctrl+C để hủy): ')
        values['SUPABASE_DB_URL'] = validate_dsn(normalize_dsn(raw_dsn, ref, password), ref)
        asyncio.run(verify_connection(root, values))
    if not values.get('SECURITY_HASH_KEY') or values['SECURITY_HASH_KEY'].startswith('development'):
        values['SECURITY_HASH_KEY'] = secrets.token_urlsafe(48)
    if not values.get('DEMO_LOGIN_ENABLED'):
        values['DEMO_LOGIN_ENABLED'] = 'false'
    mode = values.get('APP_MODE') or 'simple'
    frontend = {'NEXT_PUBLIC_SUPABASE_URL': url, 'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY': publishable,
                'NEXT_PUBLIC_APP_MODE': mode}
    # Keep unrelated settings and comments, including the existing restricted DSN.
    updates = {key: values[key] for key in (
        'SUPABASE_URL', 'SUPABASE_PUBLISHABLE_KEY', 'SUPABASE_SECRET_KEY',
        'SUPABASE_JWKS_URL', 'SUPABASE_DB_URL', 'SECURITY_HASH_KEY',
        'DEMO_LOGIN_ENABLED',
    )}
    save_pair(root, updates, frontend)
    print('Kiểm tra Auth và DB thành công. Đã lưu cả hai file env (không hiển thị giá trị bí mật).')
