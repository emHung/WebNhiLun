# Kiến trúc hệ thống

Ngày đối chiếu: 01/12/2026.

Ứng dụng là monorepo gồm Next.js và một backend FastAPI. Supabase cung cấp Auth, PostgreSQL và Storage. Không chia microservice, không có hàng đợi hoặc Redis được yêu cầu cho luồng lõi.

```mermaid
flowchart LR
  U[Trình duyệt] --> N[Next.js App Router]
  U --> A[Supabase Auth]
  N -->|API rewrite /api/v1| F[FastAPI]
  F -->|JWT và quyền hiện tại| A
  F -->|asyncpg và transaction| D[(Supabase PostgreSQL)]
  F -->|Khóa bí mật phía server| S[Supabase Storage]
```

## Trách nhiệm

| Lớp | Thực hiện | Mã nguồn chính |
|---|---|---|
| Next.js 15.5.28, TypeScript, React 18 | Route, giao diện, form, trạng thái tải/lỗi, điều hướng theo vai trò | `frontend/app`, `frontend/components`, `frontend/middleware.ts` |
| FastAPI, Pydantic | Xác thực JWT, quyền server, validation, nghiệp vụ, giới hạn tần suất, upload, audit | `backend/app` |
| PostgreSQL | Quan hệ, unique/FK, khóa dòng, transaction, giờ/chứng nhận | `supabase/migrations` |
| Supabase Auth | Tài khoản, mật khẩu, phiên, MFA | SDK phía frontend và `auth_routes.py` |
| Storage | Banner, avatar, giấy tờ tổ chức, PDF chứng nhận | `backend/app/services/storage.py` |

Backend đã tách thành ba lớp: `routers` nhận HTTP/giữ contract và dependency; `services/*_service.py` xử lý nghiệp vụ và transaction; `repositories` chạy SQL với cùng connection. `api.py` chỉ ghép router. Schema Auth ở `schemas_auth.py`, `auth_routes.py` giữ đường import tương thích và endpoint mỏng. Dữ liệu phục vụ JWT, rate limit và artifact PDF cũng có repository riêng.

Swagger gom endpoint theo nhóm. Có 74 thao tác OpenAPI sau bổ sung CRUD và logout; 68 thao tác cũ được kiểm tra bằng snapshot contract. [Chi tiết ba lớp](07-backend-three-layer.md).

Frontend chỉ sử dụng URL và Publishable Key công khai. Secret Key và URI DB thuộc backend. API xác định quyền bằng hồ sơ thực tế trên server; menu chỉ giúp điều hướng, không phải hàng rào bảo mật.

## Hai chế độ sản phẩm

`APP_MODE=simple` và `NEXT_PUBLIC_APP_MODE=simple` là mặc định. Có sáu nhóm nghiệp vụ: tài khoản/hồ sơ; tổ chức; hoạt động; đăng ký; điểm danh/chứng nhận; quản trị/audit. Thông báo cơ bản vẫn giữ.

Simple ẩn/chặn Stories, yêu thích, tài liệu cá nhân, admin theme; lịch riêng chuyển về dashboard. Không gắn `LiveDataSync` và `ThemeSync` toàn cục. Dữ liệu, schema, bucket và component đầy đủ vẫn được giữ; không có thao tác xóa dữ liệu khi đổi chế độ.

Đặt cả hai biến thành `full`, build frontend và khởi động lại hai dịch vụ để khôi phục. Các route phụ vẫn xuất hiện trong kết quả build; middleware frontend và middleware backend quyết định quyền truy cập theo chế độ.

## Luồng dữ liệu

`useLoad` tải dữ liệu qua `apiRequest`. Thao tác ghi của người dùng phát tín hiệu làm mới các truy vấn liên quan. Trong simple, thay đổi từ tài khoản khác cần tải lại trang hoặc dùng nút làm mới; không tuyên bố đồng bộ Realtime liên tục.

Trang chủ simple chỉ yêu cầu danh sách hoạt động, không tạo số liệu tác động giả hoặc nhúng bản ghi demo trong component. Nội dung hướng dẫn tĩnh thuộc giao diện; dữ liệu hoạt động, hồ sơ, đơn và chứng nhận thuộc API/DB.

## Ranh giới bảo mật và triển khai

Backend dùng tài khoản `volunteerhub_api`, TLS xác minh CA/hostname, quyền sở hữu và vai trò cho tài nguyên. Mật khẩu do Supabase Auth xử lý; ứng dụng không tự lưu mật khẩu thô vào bảng hồ sơ. Các token SSR còn được SDK phía trình duyệt sử dụng: hiện chưa phải kiến trúc cookie hoàn toàn HttpOnly/BFF.

Production yêu cầu HTTPS, CORS theo domain thật, MFA admin và demo tắt. Hiện chưa chốt domain hoặc dịch vụ backup/cảnh báo ngoài hệ thống. Không coi build hoặc kiểm thử offline là bằng chứng đã sẵn sàng mở công khai.
