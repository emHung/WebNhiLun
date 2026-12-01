# Chia sẻ API cho giảng viên bằng Tailscale Funnel

## Chuẩn bị và chạy

Máy cần cài Tailscale. Nếu chưa đăng nhập, `start.bat` và `teacher-api.bat --tunnel` mở trang đăng nhập chính thức và chờ bạn hoàn tất trong trình duyệt. Nếu tài khoản đang ngắt kết nối, CLI thử kết nối lại mà không dùng `--reset` hoặc thay cấu hình mạng tùy chỉnh. Người xem không cần cài Tailscale. Công cụ không tự nhập mật khẩu hoặc xác nhận cấp quyền thay bạn.

`start.bat` hiện tự mở web/API/Funnel theo thứ tự trong **một CMD**, bảng trạng thái hiển thị URL Swagger công khai. Nhấn Ctrl+C tại CMD để dừng cả hệ thống. Không chạy thêm `teacher-api.bat --tunnel` nếu đã dùng cách này. Các hướng dẫn cửa sổ Funnel riêng dưới đây chỉ áp dụng khi chạy thủ công bằng `teacher-api.bat`.

Nếu muốn mở từng phần thủ công:

1. Chạy backend/web bằng `start.bat --local-only` hoặc lệnh trong [hướng dẫn local](05-local-setup.md).
2. Kiểm tra công cụ và kết nối DB:

   ```bat
   teacher-api.bat --check
   ```

3. Mở đường dẫn công khai:

   ```bat
   teacher-api.bat --tunnel
   ```

4. Mở URL `/docs` được in ra. Dùng gốc HTTPS đó làm `baseUrl` trong [Postman](api/README.md).
5. Nhấn Ctrl+C để dừng proxy và tiến trình Funnel. Máy phải bật, có mạng và backend phải tiếp tục chạy trong lúc kiểm thử.

Không dùng `--bg`: Funnel chạy cùng cửa sổ bàn giao, không tự giữ đường công khai sau khi đóng công cụ. Địa chỉ theo tên thiết bị/mạng Tailscale có thể dùng lại khi các tên này không đổi; địa chỉ không có nghĩa dịch vụ luôn online. Không ghi địa chỉ máy thật vào tài liệu Git.

## Luồng và phạm vi chia sẻ

```text
Giảng viên → HTTPS Tailscale Funnel → proxy 127.0.0.1:8765 → FastAPI 127.0.0.1:8000 → Supabase
```

Proxy chỉ mở `/api/v1/*`, `/docs`, `/redoc`, `/openapi.json`; chặn riêng `/api/v1/auth/demo-login*`. Không đưa frontend, file máy tính hay toàn bộ cổng backend lên Internet. Tailscale Serve chỉ chia sẻ trong mạng Tailscale; công cụ này chủ động dùng Funnel để công khai cho giảng viên.

JWT, role, ownership, session expiry, MFA và rate limit vẫn do backend kiểm tra. Người biết URL có thể gọi các endpoint vốn công khai; API cần đăng nhập vẫn cần Bearer token. Tunnel không thay thế phân quyền.

## Kiểm tra trước khi mở

`--check` kiểm tra CLI Tailscale, trạng thái kết nối, quyền Funnel và không có cấu hình Serve/Funnel đang dùng. Sau đó gọi liveness/readiness qua logic proxy, yêu cầu HTTP 200 với trạng thái `ok`/`ready`, đồng thời kiểm tra cổng proxy còn trống. Không mở listener hoặc tạo tunnel.

Nếu máy đã có bất kỳ cấu hình Serve/Funnel, công cụ dừng để giữ nguyên dịch vụ khác. Không gọi `funnel reset`, không đổi tài khoản đang kết nối hoặc ghi đè dịch vụ hiện có. Nếu thấy cấu hình đang tồn tại, xem `tailscale funnel status` và dừng đúng cửa sổ đang chạy; không reset toàn máy. `--check` chỉ kiểm tra, không đăng nhập hoặc mở trình duyệt.

CLI được tìm trong PATH, rồi thư mục cài Tailscale trên Windows. Thiếu phần mềm: cài từ [Tailscale chính thức](https://tailscale.com/download). Công cụ không dùng auth key/PAT riêng. Khi Funnel cần cấp quyền, công cụ mở URL chính thức do CLI trả về và hiển thị trạng thái chờ trong CMD. Bạn tự kiểm tra và bấm xác nhận; công cụ không chỉnh ACL hay nhấn đồng ý tự động. Chỉ chấp nhận URL HTTPS tại `login.tailscale.com` cho luồng đăng nhập/quản trị/Funnel, không mở URL tùy ý từ log.

`start.bat --tailscale-timeout 180` đặt thời gian chờ đăng nhập hoặc duyệt Funnel (10–900 giây). Quá hạn hoặc hủy đăng nhập thì dừng, dọn các tiến trình vừa tạo. URL đăng nhập chứa mã tạm không được in vào log hay lưu vào repo. Máy đã đăng nhập thì dùng phiên hiện tại, không đăng xuất để thử luồng này.

Chạy `teacher-api.bat` không tham số nếu chỉ muốn mở proxy local. Thêm `--public-https` khi proxy thực sự phục vụ đường HTTPS; `--tunnel` tự bật tùy chọn này.

## Cấu hình và giới hạn

| Tham số | Mặc định |
|---|---|
| `--upstream` | `http://127.0.0.1:8000` |
| `--port` | `8765`, chỉ bind loopback |
| `--https-port` | `443`; có thể chọn `8443` hoặc `10000` |
| `--request-limit` | `8388608` byte, quá giới hạn trả 413 |
| `--response-limit` | `16777216` byte, quá giới hạn trả 502 |
| `--timeout` | 30 giây, quá hạn trả 504 |

Upstream chỉ chấp nhận HTTP loopback IPv4, không path hoặc credential. Cổng proxy phải khác backend. Proxy giới hạn 16 kết nối đồng thời; backend có thể giới hạn nhỏ hơn. Không hỗ trợ WebSocket/SSE, không tự retry thao tác ghi. Redirect tới upstream đổi thành đường dẫn tương đối; redirect domain khác bị chặn. Response nén không mong đợi bị từ chối để giữ giới hạn dung lượng.

Proxy bỏ Cookie/Set-Cookie và forwarding header từ người gọi, giữ Authorization; tự tạo `X-Forwarded-Proto: https` khi bật chế độ HTTPS. Backend chỉ được tin reverse proxy loopback, không đặt trusted proxy thành `*` hoặc tắt kiểm tra HTTPS/MFA. Đây là ranh giới tin cậy của máy local; không dùng trên máy có tiến trình local không tin cậy.

Không ghi access log/header/body/query hoặc phát lại log Tailscale thô. Tiến trình con không nhận biến secret Supabase, token Cloudflare hoặc biến `TS_*`/`TAILSCALE_*` kế thừa. Tailscale sử dụng phiên đăng nhập sẵn của ứng dụng. Công cụ không lưu thông tin tài khoản/mạng trong repo.

Swagger/ReDoc có CSP riêng cho CDN JS/CSS, schema và API cùng origin. Không cần mở rộng CORS chỉ để dùng Swagger. Không bật debug/request logging chứa dữ liệu nhạy cảm.

## Tài khoản kiểm thử

Giảng viên dùng tài khoản thử riêng, quyền tối thiểu; Admin vẫn cần MFA. Không chia sẻ Secret Key, DB password hoặc tài khoản admin chung. Lấy access token bằng `/api/v1/auth/login`, nhập vào Swagger **Authorize** hoặc biến Postman riêng. Publishable Key không thay thế token người dùng. Không chạy toàn bộ request ghi lên dữ liệu thật mà chưa chuẩn bị dữ liệu kiểm thử riêng.

## Kiểm chứng ngày 01/12/2026

Đã xác nhận trên máy có Tailscale 1.104.7: `/docs`, `/openapi.json`, DB readiness và danh sách hoạt động công khai trả 200; Admin không token và logout không token trả 401; demo-login và `/.env` trả 404. Truy cập `/health` qua DNS công khai và địa chỉ relay Funnel trả HTTPS 200, không dựa riêng vào đường Serve trong tailnet. Đây là kiểm tra chỉ đọc/anonymous, chưa phải nghiệm thu mọi nghiệp vụ bằng tài khoản của giảng viên.

Kiểm thử offline không gọi mạng/DB:

```bat
backend\.venv\Scripts\python.exe -m unittest discover -s backend/tests -p test_teacher_tunnel.py -v
```

Tham khảo [CLI Tailscale Funnel](https://tailscale.com/docs/reference/tailscale-cli/funnel). Cloudflare Quick Tunnel từng được dùng ở lần kiểm thử trước; công cụ hiện tại đã chuyển sang Tailscale Funnel.
