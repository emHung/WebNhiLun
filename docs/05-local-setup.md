# Chạy local và thiết lập Supabase

## Chuẩn bị

Cần Node.js phù hợp Next.js 15, npm, Python và môi trường `backend/.venv`. CI của dự án dùng Node 22 và Python 3.14; đợt rà soát này dùng Python 3.14. Không cần Docker chỉ để chạy Next.js/FastAPI kết nối Supabase Cloud.

Từ thư mục gốc, tạo virtual environment rồi cài `backend/requirements.lock` bằng Python trong môi trường đó. Trong frontend chạy `npm ci`. Không dùng pip toàn máy thay cho virtual environment.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
```

## Các lệnh Windows

| Lệnh | Hành vi |
|---|---|
| `start.bat` | Thiếu trường Supabase thì mở setup; đủ thì mở hai dịch vụ |
| `start.bat --check` | Kiểm tra trường/cấu hình và dependency, không đăng nhập hay ghi env |
| `start.bat --setup-only` | Thiết lập, kiểm tra kết nối và lưu env; chưa chạy web |
| `start.bat --setup` | Thiết lập rồi chạy hai dịch vụ |

Không kết hợp `--check` với tùy chọn setup. Cổng web lấy từ mục đầu của `FRONTEND_ORIGINS`, cổng API từ URL API phía frontend. Cổng đã bận sẽ dừng, không tự kill chương trình khác. Nhấn Ctrl+C tại từng cửa sổ để dừng dịch vụ.

## Luồng Supabase

1. CLI `supabase@3.4.0` được tải qua npx; dùng phiên hiện có hoặc mở trình duyệt để bạn đăng nhập/cấp quyền.
2. Chọn project hiện có. Cần quyền đọc project, API keys và API key secrets. Chọn tạo mới sẽ mở Dashboard để bạn xem chi phí, tạo và chuẩn bị project; script không tự tạo tài nguyên trả phí hoặc chạy bootstrap DB.
3. Đọc modern Publishable/Secret Key. CLI giữ phiên đăng nhập riêng; không chép PAT/cookie trình duyệt vào repo.
4. Dùng URI `volunteerhub_api` hiện có hoặc nhập mật khẩu bằng ô ẩn. Đây là mật khẩu runtime role, không phải mật khẩu admin `postgres`.
5. Kiểm tra Auth settings, TLS DB, role hạn chế quyền và đọc được bảng activities. Nếu direct không kết nối được, nhập Session pooler URI cổng 5432; không dùng Transaction pooler 6543 ở luồng này.
6. Sau khi kiểm tra đạt mới lưu hai env. Giữ thiết lập không liên quan, không tự bật demo; lỗi ghi file thứ hai có khôi phục cặp file trước đó.

Project mới vẫn cần schema/migrations và runtime role đúng trước khi setup kết nối thành công. Không coi wizard là công cụ triển khai DB tự động. Không tự seed dữ liệu thật hoặc đổi mật khẩu. Nếu đã cấu hình project khác, script từ chối ghi đè sang project mới.

## Phân chia biến

| File | Nhóm biến |
|---|---|
| `backend/.env` | Supabase URL, Publishable Key, Secret Key, JWKS URL, DB URL, mode, CORS, giới hạn phiên/rate/upload |
| `frontend/.env.local` | URL, Publishable Key, URL API và `NEXT_PUBLIC_APP_MODE` |
| `.env.example` | Chỉ tên trường và giá trị mẫu, không chứa tài khoản thật |

Hai biến mode phải cùng `simple` hoặc `full`. Secret không được có tiền tố `NEXT_PUBLIC_`. Biến frontend được nhúng khi build nên cần build/khởi động lại sau đổi cấu hình.

Demo mặc định tắt. Nếu cần demo local, chủ dự án cấu hình mật khẩu đủ mạnh cho từng tài khoản và đồng bộ Auth bằng quy trình seed được kiểm tra. Đổi env không tự đổi mật khẩu tài khoản đã tồn tại. Không dùng demo khi public/production.

## Chẩn đoán

- `--check` đạt không chứng minh mạng/DB đang hoạt động; dùng setup hoặc readiness để kiểm tra thực.
- `GET /api/v1/health` là liveness; `/api/v1/health/ready` cần DB sẵn sàng.
- API trả 503: kiểm tra project, mạng/DNS, CA, mật khẩu runtime và schema. Không tắt xác minh TLS để vượt lỗi.
- API phụ trả 404 trong simple là chủ ý. Lịch riêng chuyển về dashboard.
- Phiên admin cần MFA: hoàn tất luồng `/auth/mfa`, không tắt bảo vệ để thử nhanh.
- Cloudflare, HTTPS/domain, backup ngoài Supabase và cảnh báo lỗi cần cấu hình riêng trước khi public.

Chi tiết vận hành: [ops](../ops/README.md). Các script migration/seed/verify có thể ghi dữ liệu; xem dry-run và chọn đúng môi trường trước khi chạy.
