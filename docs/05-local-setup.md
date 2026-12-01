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
| `start.bat` | Thiếu trường Supabase thì mở setup; chạy FastAPI, chờ DB sẵn sàng, mở Next.js và Tailscale Funnel công khai API/docs |
| `start.bat --local-only` | Chạy web/API riêng trên máy, không mở Funnel |
| `start.bat --check` | Kiểm tra trường/cấu hình và dependency, không đăng nhập hay ghi env |
| `start.bat --setup-only` | Thiết lập, kiểm tra kết nối và lưu env; chưa chạy web |
| `start.bat --setup` | Thiết lập rồi chạy web/API và Funnel |

Không kết hợp `--check` với tùy chọn setup. Cổng web lấy từ mục đầu của `FRONTEND_ORIGINS`, cổng API từ URL API phía frontend. Cổng đã bận sẽ dừng, không tự kill chương trình khác. Nhấn Ctrl+C tại CMD điều khiển để dừng các dịch vụ do launcher tạo.

Tất cả chạy trong **một cửa sổ CMD**, có bảng trạng thái FastAPI, Supabase DB, Next.js và Tailscale Funnel. URL HTTPS `/docs` gửi cho giảng viên hiển thị dưới bảng. Ctrl+C dừng toàn bộ tiến trình do launcher tạo. Không mở ba cửa sổ dịch vụ riêng. Log thô không phát lại để tránh lộ token/dữ liệu người dùng; lỗi tiến trình hiện mã thoát, lỗi phổ biến được tóm tắt bằng nhãn cố định. Muốn điều tra sâu, dừng launcher rồi chạy riêng dịch vụ tương ứng theo hướng dẫn backend/frontend.

Cần Tailscale đã đăng nhập/có quyền Funnel và không có Serve/Funnel khác đang chạy. Proxy mặc định `127.0.0.1:8765`; `--tunnel-port` đổi cổng proxy, `--https-port` chọn 443/8443/10000. `--ready-timeout` đổi thời gian chờ API/DB, web và URL Funnel ở từng bước (mặc định 30 giây). DB chưa sẵn sàng thì không mở đường công khai. Nếu khởi động lỗi hoặc một tiến trình dừng ngoài ý muốn, chỉ dọn các tiến trình vừa tạo, không dừng dịch vụ cũ. `--check` không mở mạng công khai và không kiểm tra trạng thái Tailscale. Bảng cập nhật khi trạng thái đổi; kiểm tra DB định kỳ mỗi 5 giây qua readiness, không đọc/ghi bảng nghiệp vụ.

Nếu chưa đăng nhập Tailscale, launcher mở trình duyệt theo URL chính thức từ CLI và chờ bạn đăng nhập. Funnel chưa được bật thì mở trang cấp quyền, bạn tự xác nhận. Máy đã đăng nhập sẽ giữ nguyên phiên. `--tailscale-timeout 180` đổi thời gian chờ thao tác trình duyệt (10–900 giây); quá hạn hoặc hủy thì dừng gọn. `teacher-api.bat --tunnel` cũng hỗ trợ đăng nhập theo luồng này; `--check` tuyệt đối không mở trình duyệt. Xem [chi tiết và giới hạn](09-teacher-tunnel.md).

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
- Funnel phục vụ demo/kiểm thử; hosting/domain production, backup ngoài Supabase và cảnh báo lỗi vẫn cần cấu hình riêng trước khi vận hành công khai lâu dài.

Chi tiết vận hành: [ops](../ops/README.md). Các script migration/seed/verify có thể ghi dữ liệu; xem dry-run và chọn đúng môi trường trước khi chạy.

## Chạy thủ công không qua `start.bat`

Khi đã có `backend/.env` và `frontend/.env.local`, có thể tự mở từng dịch vụ bằng 3 terminal riêng:

1. **Backend (FastAPI)**:
```powershell
cd backend
.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
2. **Frontend (Next.js)**:
```powershell
cd frontend
npm run dev -- --hostname 127.0.0.1 --port 3000
```
3. **Mở URL Tailscale công khai (tùy chọn)**:
   - Public cả web Next.js + API (`https://<ten-may>.<tailnet>.ts.net`):
     ```powershell
     tailscale funnel 3000
     ```
   - Hoặc chỉ public API/Swagger (`/docs`):
     ```powershell
     tailscale funnel 8000
     ```
   - Nếu báo vướng cấu hình Funnel cũ, chạy `tailscale funnel reset` rồi bật lại. Khi dùng web qua domain `.ts.net`, thêm domain đó vào `FRONTEND_ORIGINS` trong `backend/.env`.
