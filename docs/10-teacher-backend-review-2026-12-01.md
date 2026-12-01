# Ghi nhận lịch sử: nâng cấp backend theo yêu cầu giảng viên — 01/12/2026

> Cập nhật tiếp theo: đã chạy 34 ca trên Supabase thật và kiểm tra đăng nhập ba tài khoản demo. Xem [biên bản mới](11-supabase-acceptance-2026-12-01.md). Các mục “chưa kiểm tra Supabase thật” bên dưới là trạng thái trước đợt nghiệm thu đó; giới hạn cụ thể hiện hành được ghi ở biên bản mới.

> Trạng thái hiện hành: [biên bản 11](11-supabase-acceptance-2026-12-01.md), [rà soát 12](12-system-review-and-tailscale-login.md), [MFA 13](13-admin-mfa-flow.md). Các số kiểm thử, Cloudflare và phần chưa xác nhận dưới đây thuộc từng giai đoạn lịch sử; không dùng để thay cho kết quả mới. Hướng dẫn bàn giao cuối file đã được cập nhật cho launcher hiện tại.

## Đã thực hiện

| Yêu cầu | Kết quả |
|---|---|
| Backend ba lớp | Router HTTP → domain service/transaction → repository SQL. Cả endpoint simple và mã full đã tách, không chỉ đổi tên thư mục |
| HTTP/JSON | 74 thao tác OpenAPI; 68 contract cũ giữ nguyên khi so sánh schema. CSV/PDF là ngoại lệ tải tệp có chủ đích |
| CRUD theo chức năng | Thêm PATCH/DELETE tổ chức có điều kiện, DELETE draft, PATCH đơn pending, DELETE đơn theo nghĩa hủy; bổ sung logout phiên hiện tại |
| Bảo vệ nghiệp vụ | Owner/role/MFA; tổ chức chưa approved không xét duyệt/điểm danh; không xóa hoạt động có lịch sử, audit append-only |
| Swagger từ xa | Proxy riêng cho API/docs/schema qua Tailscale Funnel; không đưa frontend, file hoặc endpoint demo-login ra ngoài |
| Bộ request | Collection Postman đủ 74 thao tác, environment trống, snapshot OpenAPI và checklist; thao tác ghi bị chặn mặc định đến khi mở riêng request |

## Kiểm tra local ở giai đoạn trước

- `python -m unittest discover -s backend/tests -q`: chạy 103 bài; 101 đạt, hai integration test opt-in bỏ qua ở lệnh thông thường.
- `python backend/scripts/test_local_postgres.py`: integration test riêng đạt trên PostgreSQL 17 Docker, runtime `volunteerhub_api` không quyền admin. Container chỉ bind loopback, không mount volume và tự dừng/xóa khi xong.
- Workflow thật qua HTTP → service → repository kiểm tra: hồ sơ tổ chức và duyệt; draft xóa/chặn khác chủ; rejected sửa gửi lại; nộp/chống trùng/sửa đơn; hai yêu cầu duyệt tranh một chỗ có đúng một 200 và một 409; điểm danh tạo chứng nhận/cộng giờ; thu hồi rút giờ/chứng nhận; hủy đơn trả chỉ tiêu; runtime không xóa audit được.
- Fixture PostgreSQL chỉ dựng bảng/hàm nền Supabase tối thiểu để chạy schema; dependency xác thực trong test được thay bằng người dùng local. Đây không phải kiểm thử Supabase Auth/Storage thật hoặc dịch vụ đăng nhập giả đem public.
- Build Next.js/TypeScript đạt. Bandit backend đạt ngưỡng medium-severity/medium-confidence; còn 2 finding low và 9 medium/confidence-low, không được gọi là hoàn toàn không có rủi ro.
- CSP Swagger được tách riêng để tải được asset UI; API JSON giữ CSP hạn chế. Các probe MCP/well-known không còn gây duplicate Operation ID trong OpenAPI.
- Rà soát cuối đã sửa và kiểm thử hồi quy: Admin AAL1 được logout nhưng vẫn bị chặn API quản trị; tắt tunnel trong lúc khởi động chậm không để lại cloudflared; GET PDF trong Postman cũng cần `allowRequest` vì có thể tạo cache trên Storage/DB.

## Kiểm tra kết nối thật, chỉ đọc ở giai đoạn trước

Backend dùng cấu hình riêng hiện có, không sửa/seed/migration DB thật. Liveness, Supabase DB readiness và danh sách hoạt động công khai đã trả HTTP 200. Qua URL HTTPS Quick Tunnel: `/docs`, `/openapi.json`, readiness và danh sách công khai trả 200; admin không token trả 401; demo-login qua proxy trả 404.

Sau kiểm tra Cloudflare ở trên, công cụ đã chuyển sang Tailscale Funnel theo lựa chọn của chủ dự án. Kiểm tra HTTPS/anonymous được chạy lại thành công; `/health` cũng trả 200 qua DNS công khai và relay Funnel. Không lưu địa chỉ máy/tailnet thật vào Git. Chạy `teacher-api.bat --tunnel` để lấy URL hiện tại. Máy và các tiến trình backend/tunnel phải tiếp tục chạy để thầy truy cập; Ctrl+C dừng đường công khai. Xem cấu hình và giới hạn tại [hướng dẫn Funnel](09-teacher-tunnel.md).

## Các giới hạn được ghi nhận ở giai đoạn trước

- Kiểm thử full-mode trên DB dựng mới phát hiện thiếu ba cột Stories: `author_name`, `author_avatar`, `thumbnail_url`. Đã bổ sung migration `20261201093003_story_author_fields.sql` và kiểm thử lại thành công trên PostgreSQL Docker. Migration chưa áp dụng lên Supabase thật; cần chạy trước khi nghiệm thu full-mode trên project đó.
- Chưa dùng tài khoản Supabase thật để ghi dữ liệu, xét duyệt, điểm danh, tải PDF/Storage hoặc gọi logout; chỉ kiểm tra provider logout bằng mock và nghiệp vụ/SQL trên DB cục bộ riêng.
- Thầy cần tài khoản thử riêng và token đúng quyền, admin cần MFA. Chia sẻ thông tin qua kênh riêng; không đưa credential vào repo, ảnh hoặc URL.
- Chưa chạy mới SonarQube Cloud Quality Gate. Chưa có domain production, lịch backup/khôi phục và cảnh báo ngoài hệ thống đã nghiệm thu.
- Chưa có API vô hiệu hóa/xóa tài khoản. Không ghi báo cáo rằng đã đủ hard-delete mọi tài nguyên; đối chiếu ma trận CRUD và phạm vi sáu nhóm với giảng viên.
- Những credential từng lộ vẫn cần chủ tài khoản thu hồi/đổi; việc không commit chúng không chứng minh đã xoay khóa.

## Lệnh bàn giao

```powershell
.\start.bat
```

`start.bat` tự mở web/API/Funnel; thiếu phiên Tailscale sẽ mở trang đăng nhập, cần cấp quyền Funnel sẽ mở trang xác nhận để người dùng tự hoàn tất. Không khởi động thêm tunnel khi bảng đã báo Funnel hoạt động. `start.bat --local-only` chỉ chạy web/API. Giảng viên dùng tài khoản demo theo lựa chọn chủ dự án, Admin vẫn cần MFA. Import [collection](api/teacher.postman_collection.json) và [environment](api/teacher.postman_environment.json), điền `baseUrl` bằng gốc HTTPS được in ra và token trong môi trường riêng. Không dùng Collection Runner gửi tất cả request ghi lên DB thật. [Checklist nghiệm thu](08-teacher-api-checklist.md) · [hướng dẫn tunnel](09-teacher-tunnel.md).

## Cập nhật công cụ chạy một CMD

`start.bat` dùng `scripts/start_local.py` điều phối và `scripts/local_runtime.py` giám sát tiến trình/bảng trạng thái. Không mở ba console riêng; Ctrl+C dọn các tiến trình do launcher tạo. Bảng hiển thị web, API, DB readiness và URL Funnel. Có kiểm thử lỗi khởi động, dọn tiến trình, mất kết nối DB, ẩn log nhạy cảm và bảng ở cửa sổ hẹp. Đã chạy thực web/API/Funnel và đối chiếu HTTP. Thử dừng tiến trình API thực: bộ giám sát báo mã thoát, tự dọn web/tunnel, ba cổng được giải phóng và cấu hình Funnel trở về rỗng. Các giới hạn kiểm thử Supabase thật ở trên vẫn giữ nguyên.
