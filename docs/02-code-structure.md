# Cấu trúc mã và giao diện

```text
frontend/
  app/                       Route, layout gốc và CSS chung
  components/simple/         Màn hình cho bản rút gọn
  components/portal/         Shell, component chung, màn hình đầy đủ
  hooks/use-api-query.ts     useLoad và vòng đời truy vấn
  lib/                       API client, models, auth, media, phạm vi module
  public/legacy/             CSS và ảnh tham chiếu; có ảnh WebP nhiều kích thước
  middleware.ts             Chặn route, phiên, vai trò và security headers
backend/
  app/main.py               FastAPI, lifecycle, middleware và lỗi chuẩn hóa
  app/api.py                Endpoint nghiệp vụ chính
  app/auth_routes.py        Đăng nhập/đăng ký/khôi phục/hoạt động phiên
  app/schemas.py            Pydantic input contracts
  app/core/                 Cấu hình, DB, JWT, phiên, rate limit, product scope
  app/services/             Storage, upload, PDF, pagination, certificate cache
  scripts/                  Seed, migration, kiểm tra, backup, monitoring
  tests/                    Bộ unittest offline
  data/                     Nguồn nhập/seed, không phải DB thay thế khi chạy web
supabase/
  migrations/               SQL migration; không tự chạy khi mở web
  full_schema.sql           Snapshot hỗ trợ bootstrap; không chạy lại tùy tiện
scripts/
  start_local.py            Đọc env và mở hai dịch vụ riêng
  setup_supabase.py         Đăng nhập CLI, chọn project, kiểm tra và lưu env
docs/                       Tài liệu hiện hành
ops/                        Runbook vận hành bổ trợ
start.bat                   Điểm vào Windows
```

## Component và hàm nên đọc trước

| Thành phần | Trách nhiệm chính |
|---|---|
| `RootLayout` | CSS chung, SessionGuard; LiveDataSync/ThemeSync chỉ mode full |
| `PortalShell` | Header, menu, tài khoản, footer |
| `VolunteerWorkspaceFrame` | Sidebar thống nhất theo vai trò/phạm vi |
| `SimpleHomePage` | Hero, tìm kiếm GET, danh sách API, trạng thái lỗi/thử lại, ba bước tham gia |
| `SimpleProfilePage` | Hồ sơ cơ bản và cập nhật thông tin |
| `SimpleVolunteerDashboard` | Đơn cá nhân, lọc trạng thái, hủy đơn, làm mới đơn/giờ |
| `SimpleCreateActivityPage` | Form một trang, bản nháp, banner và gửi duyệt |
| `ActivityCard`, `MediaImage`, `StatusMessage` | Tái sử dụng thẻ hoạt động, ảnh tối ưu, trạng thái tải/lỗi |
| `apiRequest`, `useLoad` | Gọi API và làm mới truy vấn liên quan |
| `get_current_user`, `require_roles` | Kiểm tra người dùng và quyền phía backend |
| `store_activity`, `review_application`, `checkin_application` | Ghi hoạt động, duyệt đơn, điểm danh trong transaction |
| `certificate_file` | Tái sử dụng PDF đã sinh theo trạng thái/artifact |
| `needs_setup`, `read_config`, `child_env` | Phát hiện thiếu env, kiểm tra cấu hình, tách môi trường tiến trình |
| `configure`, `verify_connection`, `save_pair` | Thiết lập Supabase, kiểm tra chỉ đọc, lưu cặp env có khôi phục khi lỗi |

## Bố cục Trang chủ simple

`PortalShell` → `main` → hero (`section`, một `h1`, ảnh) → tìm kiếm (`form`, `label`, `input`, `button`) → hoạt động (`section`, `h2`, các `article` từ ActivityCard) → hướng dẫn (`section`, `ol/li`) → lời mời tham gia (`section`, Link). CSS riêng ở `SimpleHomePage.module.css`, tránh đổi kiểu trên trang khác.

Ảnh hero dùng `MediaImage`, srcset WebP, tải ưu tiên cao. Danh sách dùng dữ liệu `/activities?limit=6`; lỗi tải không biến thành dữ liệu demo. Form tìm kiếm chuyển `search` sang trang `/activities`.

## Cách sửa để người mới dễ theo dõi

1. Bắt đầu từ route trong `frontend/app`, lần đến component simple/portal.
2. Đọc model trong `frontend/lib/models.ts`, payload trong `backend/app/schemas.py`.
3. Tìm endpoint trong `api.py`/`auth_routes.py`, kiểm tra dependency quyền trước SQL.
4. Nếu đổi dữ liệu, đọc migration và transaction liên quan trước khi sửa.
5. Chạy kiểm tra tương ứng; khi đổi UI kiểm tra thêm trình duyệt và kích thước nhỏ.

`api.py` vẫn là module lớn. Có thể tách dần thành router theo nghiệp vụ và service theo transaction khi tiếp tục phát triển; chưa thực hiện refactor toàn bộ để tránh thay đổi hành vi ngoài phạm vi. Giảm menu không đồng nghĩa giảm toàn bộ số file hoặc bundle JavaScript.
