# VolunteerHub FastAPI

> Tài liệu hiện hành: [kiến trúc](../docs/01-system-architecture.md), [API/routes](../docs/04-api-and-routes.md), [chạy local](../docs/05-local-setup.md), [rà soát 30/11/2026](../docs/06-review-2026-11-30.md). Kết quả kiểm thử DB thật bên dưới là ghi nhận lịch sử, không phải kết quả chạy lại trong đợt này. Wizard hiện không tự tạo project, bootstrap DB hoặc seed.

FastAPI là lớp API nghiệp vụ của ứng dụng. Dịch vụ xác thực Supabase access token, tải role hiện tại từ `public.profiles`, thực thi truy vấn PostgreSQL và chỉ dùng khóa bí mật cho thao tác Storage phía máy chủ.

Backend hiện chia ba tầng: `routers/` nhận HTTP, `services/` xử lý nghiệp vụ và transaction, `repositories/` truy vấn SQL. `api.py` chỉ ghép router. Xem [kiến trúc ba tầng](../docs/07-backend-three-layer.md), [bộ API cho giảng viên](../docs/08-teacher-api-checklist.md) và [kết quả kiểm tra 01/12](../docs/10-teacher-backend-review-2026-12-01.md). Auth có thêm `POST /api/v1/auth/logout` thu hồi phiên hiện tại.

## Chạy ở máy phát triển

1. Dùng Python 3.11 trở lên.
2. Tạo `backend/.env` từ `.env.example` (hoặc chạy `start.bat` ở thư mục gốc để tự tạo). Secret Key chỉ dùng trong backend cho Storage/seed admin; không đặt ở frontend.
3. Đặt mật khẩu riêng tối thiểu 12 ký tự cho ba tài khoản demo trong `DEMO_PASSWORD_USR_001`, `DEMO_PASSWORD_USR_002` và `DEMO_PASSWORD_USR_003`. Bật `DEMO_LOGIN_ENABLED=true` khi cần nút đăng nhập demo ở môi trường phát triển; endpoint luôn bị khóa ở production.
4. Chế độ phạm vi `APP_MODE=simple` (mặc định) chỉ bật 6 module lõi và trả 404 cho các prefix mở rộng (`/stories`, `/admin/stories`, `/admin/themes`, `/me/favorites`, `/me/story-likes`, `/me/documents`); đặt `APP_MODE=full` để mở toàn bộ.
5. Trong thư mục `backend`, cài dependency từ `requirements.txt` rồi chạy `uvicorn app.main:app --reload`; tài liệu OpenAPI ở `/docs`, trạng thái API ở `/api/v1/health`.

## API đã có

- Auth (`auth_routes.py` & `api.py`): `POST /api/v1/auth/login`, `/register`, `/recover`, `/activity`, `/demo-login/{role}` và `GET /api/v1/auth/me` (có rate limit và kiểm tra phiên idle/max-age).
- Hồ sơ, thông báo và đơn đăng ký cá nhân (`/me/profile`, `/me/avatar`, `/me/applications`, `/notifications`).
- Danh sách/chi tiết hoạt động công khai, nộp đơn và hủy đơn.
- Organizer: danh sách hoạt động/ứng viên, duyệt đơn, điểm danh, xuất CSV, tạo hoạt động và tải banner/tài liệu tổ chức lên Storage.
- Admin: duyệt tổ chức/hoạt động, xem và xuất audit log (`ADMIN_MFA_REQUIRED=true` yêu cầu AAL2 MFA cho thao tác admin).
- Chứng nhận: danh sách cá nhân, tải PDF (`GET /api/v1/certificates/{code}/pdf`) và xác minh công khai theo mã.
- Module mở rộng khi `APP_MODE=full`: Stories (`/stories`, `/stories/upload-image`, `/stories/{id}/like`, `/admin/stories`), yêu thích (`/me/favorites`), tài liệu cá nhân (`/me/documents`) và theme (`/admin/themes`).
- Upload giấy tờ dùng bucket riêng `organization-docs`; API cấp signed URL ngắn hạn cho admin xem tài liệu.

Các thay đổi nghiệp vụ quan trọng chạy trong transaction PostgreSQL. Việc nộp đơn khóa hoạt động để kiểm tra sức chứa; unique constraint ngăn một tài khoản nộp trùng. Điểm danh tạo chứng nhận và cộng giờ trong cùng transaction.

## Giới hạn đã biết

- Tài khoản demo được tạo idempotent trong Supabase Auth bởi seed khi chạy `--apply`; mật khẩu riêng của từng role phải được đặt trong backend `.env`. Không dùng mật khẩu cũ trong dữ liệu legacy.
- Tài khoản đã xác thực có thể đăng ký hồ sơ tổ chức; quyền organizer được cấp sau khi gửi hồ sơ và tổ chức vẫn phải chờ admin duyệt.
- API đã được kiểm tra với database thật bằng bộ kiểm thử có dữ liệu riêng và dọn sau chạy. Email khôi phục/xác nhận cần nghiệm thu bằng hộp thư thật; quét QR bằng camera cần trình duyệt hỗ trợ BarcodeDetector.

## Migration và kiểm tra sau sửa

- Xem trước: `python scripts/migrate_repair.py --file supabase/migrations/TEN_FILE.sql` (đường dẫn tính từ gốc dự án).
- Áp dụng file đã xem: thêm `--apply`. Không sửa nội dung migration đã áp dụng; tạo file tiếp theo.
- Kiểm thử API: từ backend chạy `python scripts/verify_system.py`. Script tạo tài khoản/hoạt động QA, kiểm tra 42 điều kiện rồi xóa đúng dữ liệu và PDF do lượt chạy tạo ra. Không chạy nhiều lượt đồng thời; giới hạn đăng nhập demo áp dụng bình thường.
- Kiểm thử Stories/Storage riêng: từ backend chạy `python scripts/verify_content.py`; 12 điều kiện và dọn bản ghi/tệp riêng.
- Realtime: từ frontend chạy `node scripts/verify-realtime.mjs`; cần backend ở cổng 8000. Chỉ tạo rồi xóa tín hiệu kiểm tra riêng, kiểm tra quyền của chủ tài khoản và khách.
- PDF dùng reportlab và font Unicode. Trên máy Linux đặt `PDF_FONT_PATH` đến font TTF phù hợp; mặc định thử DejaVuSans. Trên Windows thử Arial.
- Readiness DB: `GET /api/v1/health/ready`; liveness vẫn tách riêng.
- Publication chỉ chứa bảng tín hiệu `change_events`, có RLS. Không cấp quyền đọc toàn bộ đơn/hồ sơ cho client.
- `historical_approved_count` giữ số liệu người tham gia legacy chưa có hồ sơ chi tiết; bộ đếm = baseline + đơn approved không phải lịch sử. Giờ = tổng chứng nhận hiện còn hiệu lực.
- Seed bootstrap dừng khi đã có hoạt động trong DB để tránh ghi đè giao dịch thật.

## Tối ưu truy vấn và PDF (16/10/2026)

- `/notifications`, `/stories`, `/organizer/applicants` trả `data={items,total,page,limit,pages}`; xem contract đầy đủ ở `VolunteerHub_Docs/19-performance-implementation.md`.
- `/notifications/summary` trả tối đa 5 thông báo và `unread_total` của toàn tài khoản. KPI ứng viên nằm `stats`, không tính từ số dòng của trang.
- JWT/JWKS chạy trong worker thread, truy vấn profile vẫn qua asyncpg và quyền server giữ nguyên.
- PDF lưu ở `certificates/<user>/<code>/<content-hash>.pdf`. HIT đọc lại tệp riêng; MISS chỉ sinh một lần trong transaction khóa theo mã. Nội dung/ngày/người nhận/giờ/template đổi sẽ dùng hash khác. Không đổi URL thành public.
- `python scripts/verify_optimizations.py`: 14 điều kiện phân trang, count, filter và quyền; dọn đúng ID do lượt chạy tạo.
- Migration indexes: `20261016102757_paginated_query_indexes.sql`. Không cần đổi policies/grants cho các tối ưu này.
