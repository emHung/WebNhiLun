<div align="center">

# VolunteerHub · NhiLun

**Kết nối tình nguyện viên — tổ chức hoạt động — ghi nhận đóng góp**

[![Code quality](https://github.com/emHung/WebNhiLun/actions/workflows/quality.yml/badge.svg)](https://github.com/emHung/WebNhiLun/actions/workflows/quality.yml)
![Next.js](https://img.shields.io/badge/Next.js-15.5.28-111827?logo=nextdotjs)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)
![Supabase](https://img.shields.io/badge/Auth_DB_Storage-Supabase-3FCF8E?logo=supabase&logoColor=white)

[Bắt đầu](#5-cài-đặt-và-chạy) · [Giao diện](#3-hình-ảnh-giao-diện) · [Kiến trúc](#4-kiến-trúc-hệ-thống) · [Sitemap](#7-sitemap) · [API](#8-api) · [Tài liệu](docs/README.md)

</div>

## Mục lục

1. [Giới thiệu và phạm vi](#1-giới-thiệu-và-phạm-vi)
2. [Vai trò và chức năng](#2-vai-trò-và-chức-năng)
3. [Hình ảnh giao diện](#3-hình-ảnh-giao-diện)
4. [Kiến trúc hệ thống](#4-kiến-trúc-hệ-thống)
5. [Cài đặt và chạy](#5-cài-đặt-và-chạy)
6. [Cấu trúc mã nguồn](#6-cấu-trúc-mã-nguồn)
7. [Sitemap](#7-sitemap)
8. [API](#8-api)
9. [Dữ liệu và luồng nghiệp vụ](#9-dữ-liệu-và-luồng-nghiệp-vụ)
10. [Bảo mật và vận hành](#10-bảo-mật-và-vận-hành)
11. [Kiểm thử và CI](#11-kiểm-thử-và-ci)
12. [Tài liệu và hướng phát triển](#12-tài-liệu-và-hướng-phát-triển)
13. [Bàn giao backend cho giảng viên](#13-bàn-giao-backend-cho-giảng-viên)

## 1. Giới thiệu và phạm vi

VolunteerHub giúp người dùng tìm hoạt động tình nguyện, gửi đăng ký, theo dõi xét duyệt và nhận chứng nhận sau khi tham gia. Ban tổ chức quản lý hoạt động, ứng viên và điểm danh; quản trị viên kiểm duyệt tổ chức, hoạt động và theo dõi nhật ký.

Dự án dùng một frontend **Next.js App Router + TypeScript** và một backend **FastAPI**. **Supabase** cung cấp PostgreSQL, Auth và Storage. Dữ liệu nghiệp vụ lấy từ API/DB; component không chứa danh sách hoạt động demo thay cho dữ liệu thật.

### Hai chế độ sử dụng

| | `simple` — mặc định | `full` — mở rộng |
|---|---|---|
| Phạm vi | Sáu nhóm nghiệp vụ lõi, thông báo cơ bản | Các chức năng lõi và module mở rộng |
| Trang chủ | Hero, tìm kiếm, danh sách API, hướng dẫn tham gia | Giao diện đầy đủ còn lưu trong mã |
| Hồ sơ/dashboard/tạo hoạt động | Hồ sơ cơ bản, đơn cá nhân, form tạo một trang | Các khối thông tin và wizard mở rộng |
| Stories, yêu thích, tài liệu cá nhân, admin theme | Ẩn/chặn | Bật theo quyền tài khoản |
| Lịch cá nhân | Chuyển về dashboard | Trang lịch riêng |
| Realtime/ThemeSync toàn cục | Không gắn | Có mã tích hợp, cần nghiệm thu theo môi trường |

Simple không xóa bảng, dữ liệu hoặc component của full. Đổi đồng thời `APP_MODE` và `NEXT_PUBLIC_APP_MODE`, build frontend rồi khởi động lại hai dịch vụ. [Chi tiết phạm vi](ops/simplified-mode.md).

## 2. Vai trò và chức năng

| Người dùng | Các chức năng chính |
|---|---|
| Khách | Xem Trang chủ, tìm/đọc hoạt động, xác minh chứng nhận, đăng nhập/đăng ký |
| Tình nguyện viên | Hồ sơ, nộp/hủy đơn, theo dõi kết quả, thông báo, giờ đóng góp và chứng nhận |
| Ban tổ chức | Hồ sơ tổ chức, soạn/lưu nháp/gửi duyệt hoạt động, xét duyệt ứng viên, CSV, điểm danh |
| Quản trị viên | Duyệt tổ chức/hoạt động, số liệu quản trị, xem/xuất audit; yêu cầu MFA khi cấu hình bật |

Sáu nhóm nghiệp vụ lõi: **tài khoản/hồ sơ → tổ chức → hoạt động → đơn đăng ký → điểm danh/chứng nhận → quản trị/audit**. Quyền được kiểm tra tại backend; việc ẩn menu không thay thế phân quyền.

## 3. Hình ảnh giao diện

### Hình minh họa dùng trong Trang chủ mới

<p align="center">
  <img src="frontend/public/legacy/images/optimized/home-hero-volunteer-960.webp" alt="Hình minh họa cộng đồng tình nguyện dùng trong hero Trang chủ" width="680" />
</p>

Trang chủ simple hiện có phần giới thiệu, ô tìm kiếm chuyển sang danh mục hoạt động, danh sách lấy từ API, nút thử lại khi lỗi và hướng dẫn ba bước. Hình trên là **ảnh minh họa hero**, không phải ảnh chụp toàn bộ trang.

### Thư viện ảnh tham chiếu

Các ảnh dưới đây được lưu từ giao diện trước đợt rút gọn. Chúng giúp hình dung các phân hệ, **không phải bằng chứng mọi màn hình hiện tại giống ảnh hoặc đã nghiệm thu dữ liệu thật**. Một số khối chỉ có trong full.

| Danh mục hoạt động | Chi tiết hoạt động |
|---|---|
| ![Danh mục hoạt động — ảnh tham chiếu](docs/screenshots/02_activities.png) | ![Chi tiết hoạt động — ảnh tham chiếu](docs/screenshots/03_activity_detail.png) |

| Xác thực tài khoản | Quản lý ban tổ chức |
|---|---|
| ![Đăng nhập — ảnh tham chiếu](docs/screenshots/06_auth.png) | ![Quản lý ban tổ chức — ảnh tham chiếu](docs/screenshots/12_organizer_manage.png) |

| Chứng nhận | Kiểm duyệt quản trị |
|---|---|
| ![Chứng nhận — ảnh tham chiếu](docs/screenshots/09_certificates.png) | ![Kiểm duyệt — ảnh tham chiếu](docs/screenshots/14_admin_moderation.png) |

<details>
<summary>Xem thêm dashboard, hồ sơ và các màn hình mở rộng</summary>

| Dashboard đầy đủ | Hồ sơ đầy đủ |
|---|---|
| ![Dashboard đầy đủ — ảnh cũ](docs/screenshots/07_volunteer_dashboard.png) | ![Hồ sơ đầy đủ — ảnh cũ](docs/screenshots/11_profile.png) |

| Tạo hoạt động dạng wizard | Thông báo |
|---|---|
| ![Wizard tạo hoạt động — ảnh cũ](docs/screenshots/13_organizer_create_event.png) | ![Thông báo — ảnh tham chiếu](docs/screenshots/10_notifications.png) |

[Toàn bộ ảnh tham chiếu](docs/screenshots/).

</details>

## 4. Kiến trúc hệ thống

```mermaid
flowchart LR
    Browser[Trình duyệt] --> Next[Next.js App Router]
    Browser --> Auth[Supabase Auth]
    Next -->|API rewrite /api/v1| API[FastAPI]
    API --> Guard[JWT · phiên · vai trò · validation]
    Guard --> DB[(Supabase PostgreSQL)]
    API --> Storage[Supabase Storage]
    API --> Audit[Audit và lỗi có request ID]
```

| Thành phần | Công nghệ/trách nhiệm | Nguồn |
|---|---|---|
| Frontend | Next.js 15.5.28, React 18.3.1, TypeScript; UI, route, form và phiên SDK | [package.json](frontend/package.json) |
| Backend | FastAPI, Pydantic, asyncpg; nghiệp vụ và transaction | [backend/app](backend/app/) |
| Auth | Supabase Auth; tài khoản, mật khẩu, phiên, MFA | [auth_routes.py](backend/app/auth_routes.py) |
| Database | PostgreSQL; quan hệ, constraint, transaction và kiểm soát quyền | [migrations](supabase/migrations/) |
| Storage | Banner, avatar, giấy tờ và PDF; tài liệu riêng qua signed URL | [services](backend/app/services/) |
| Chất lượng | unittest, TypeScript/build, Bandit, GitHub Actions; Sonar tùy cấu hình | [workflow](.github/workflows/quality.yml) |

Ứng dụng chưa cần microservice hoặc Redis để chạy luồng lõi. `useLoad` và `apiRequest` quản lý truy vấn; thao tác ghi làm mới dữ liệu liên quan. Trong simple, cập nhật từ tài khoản khác cần làm mới trang hoặc bấm nút làm mới.

[Kiến trúc chi tiết](docs/01-system-architecture.md) · [Cấu trúc và component](docs/02-code-structure.md).

## 5. Cài đặt và chạy

### Điều kiện

- Git, Node.js/npm và Python; CI dùng **Node 22, Python 3.14**.
- Project Supabase có schema, Storage và runtime role phù hợp.
- Docker không bắt buộc khi hai ứng dụng kết nối Supabase Cloud.

### Cài dependency trên Windows

```powershell
git clone https://github.com/emHung/WebNhiLun.git
cd WebNhiLun
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
```

### Chạy bằng file BAT

```powershell
.\start.bat
```

| Lệnh | Tác dụng |
|---|---|
| `.\start.bat` | Đọc env; thiếu cấu hình thì mở setup; chạy web/API/Funnel trong một CMD có bảng trạng thái |
| `.\start.bat --local-only` | Chạy web/API trên máy, không công khai Funnel |
| `.\start.bat --check` | Kiểm tra cấu hình/dependency, không đăng nhập hoặc ghi env |
| `.\start.bat --setup-only` | Thiết lập Supabase và kiểm tra kết nối, chưa chạy web |
| `.\start.bat --setup` | Thiết lập rồi chạy web/API/Funnel |

Wizard sử dụng Supabase CLI ghim phiên bản để đăng nhập qua trình duyệt, chọn project và lấy key. Mật khẩu DB nhập bằng ô ẩn; chỉ lưu env sau khi Auth/DB kiểm tra đạt. Nếu muốn tạo project mới, wizard mở Dashboard để bạn xem chi phí; **không tự tạo tài nguyên, chạy migration hoặc seed**.

Runtime yêu cầu tài khoản DB `volunteerhub_api`, không dùng `postgres` làm tài khoản ứng dụng. Mật khẩu của hai tài khoản không thay thế cho nhau. Project mới cần được chuẩn bị schema/quyền trước.

### Cấu hình môi trường

| File | Các trường chính |
|---|---|
| `backend/.env` | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, `SUPABASE_JWKS_URL`, `SUPABASE_DB_URL`, `APP_ENV`, `APP_MODE`, `FRONTEND_ORIGINS`, `SECURITY_HASH_KEY` |
| `frontend/.env.local` | `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_APP_MODE` |

Mẫu: [backend/.env.example](backend/.env.example) và [frontend/.env.example](frontend/.env.example). Không đưa secret, mật khẩu DB hoặc token CLI sang frontend/Git. Các giới hạn phiên, upload và rate limit cấu hình tại backend.

Địa chỉ mặc định khi chạy: web `http://127.0.0.1:3000`, API `http://127.0.0.1:8000`. BAT tự cài dependency nếu thiếu, tự giải phóng port bận, mặc định mở `--public-web` (Tailscale Funnel trỏ thẳng vào Next.js `https://*.ts.net`). Tất cả chạy trong một CMD có bảng trạng thái; nhấn Ctrl+C để dừng toàn bộ.

### Chạy thủ công không qua `start.bat`

Mở 2–3 terminal riêng (khi đã có `backend/.env` và `frontend/.env.local`):
- **Backend**: `cd backend && .venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`
- **Frontend**: `cd frontend && npm run dev -- --hostname 127.0.0.1 --port 3000`
- **Public URL Tailscale (tùy chọn)**: `tailscale funnel 3000` (cả web + `/api/v1`) hoặc `tailscale funnel 8000` (chỉ API/docs).

Hướng dẫn chạy thủ công, Session pooler, lỗi DNS/CA và phân biệt check với readiness: [docs/05-local-setup.md](docs/05-local-setup.md).

## 6. Cấu trúc mã nguồn

```text
WebNhiLun/
├── frontend/
│   ├── app/                    Route, layout, trang và CSS chung
│   ├── components/
│   │   ├── simple/             Giao diện rút gọn
│   │   └── portal/             Shell, component chung và bản đầy đủ
│   ├── hooks/                  Hook truy vấn và vòng đời dữ liệu
│   ├── lib/                    API client, models, auth, media, product scope
│   ├── public/legacy/          CSS/ảnh tham chiếu, ảnh tối ưu nhiều kích thước
│   └── middleware.ts           Phiên, vai trò, route và security headers
├── backend/
│   ├── app/
│   │   ├── main.py             Khởi tạo FastAPI, middleware, lỗi và lifecycle
│   │   ├── api.py              Ghép router nghiệp vụ
│   │   ├── routers/            HTTP adapters theo phân hệ
│   │   ├── auth_routes.py      HTTP adapter xác thực
│   │   ├── schemas.py          Input contracts
│   │   ├── core/              Config, DB, JWT, phiên, rate limit, scope
│   │   ├── repositories/      SQL, truy cập dữ liệu
│   │   └── services/          Nghiệp vụ, transaction, Storage/PDF
│   ├── scripts/               Migration, seed, verify, backup, monitoring
│   ├── tests/                 Kiểm thử offline
│   └── data/                  Nguồn seed/import
├── supabase/migrations/       SQL migration
├── scripts/                   Startup, setup và công cụ hỗ trợ
├── docs/                      Kiến trúc, API, hướng dẫn và báo cáo
├── ops/                       Runbook vận hành
├── .github/workflows/         CI
└── start.bat                  Điểm vào trên Windows
```

Đọc luồng một chức năng: **route → component → apiRequest/useLoad → endpoint → schema/quyền → service/SQL**. [Bản đồ hàm và component](docs/02-code-structure.md).

## 7. Sitemap

```mermaid
flowchart TD
    Home[Trang chủ /] --> Activities[Hoạt động /activities]
    Activities --> Detail[Chi tiết /activities/identifier]
    Home --> About[Giới thiệu /about]
    Home --> Login[Xác thực /auth]
    Login --> Dash[Điều hướng theo vai trò /dashboard]
    Dash --> V[Volunteer]
    Dash --> O[Organizer]
    Dash --> A[Admin]
    V --> My[Đơn cá nhân /volunteer/dashboard]
    V --> Cert[Chứng nhận /certificates]
    O --> Manage[Quản lý /organizer/manage]
    O --> Create[Tạo hoạt động /organizer/create-event]
    A --> Moderate[Kiểm duyệt /admin/moderation]
```

| Nhóm | Route |
|---|---|
| Công khai | `/`, `/activities`, `/activities/[identifier]`, `/about`, `/certificates/verify`, `/privacy`, `/terms` |
| Xác thực | `/auth`, `/auth/reset`, `/auth/mfa`, callback `/auth/callback` |
| Người dùng đã đăng nhập | `/dashboard`, `/profile`, `/notifications` |
| Volunteer | `/volunteer/dashboard`, `/volunteer/apply/[activityId]`, `/certificates` |
| Organizer | `/organizer/manage`, `/organizer/create-event` |
| Admin | `/admin/moderation` |
| Full | `/stories`, `/favorites`, `/schedule`, `/admin/stories`, `/admin/theme-settings` |
| Hệ thống | `/forbidden`, catch-all chuyển URL `.html` cũ |

`/schedule` chuyển về dashboard trong simple. Quyền cụ thể kiểm tra ở middleware và API; bảng trên là cách nhóm màn hình, không phải cam kết mọi tài khoản đều truy cập được. Có **26 file page.tsx** và callback riêng tại lần đối chiếu 30/11/2026. [Danh mục đầy đủ](docs/04-api-and-routes.md).

## 8. API

API nghiệp vụ dùng prefix **`/api/v1`**. Các endpoint riêng yêu cầu header `Authorization: Bearer <access_token>`; backend kiểm tra cả phiên/vai trò/quyền tài nguyên. Không dùng Publishable Key thay cho access token người dùng.

### Khám phá contract

| Đường dẫn | Nội dung |
|---|---|
| `http://127.0.0.1:8000/docs` | Swagger UI khi backend đang chạy |
| `http://127.0.0.1:8000/openapi.json` | OpenAPI sinh từ FastAPI |
| `/api/v1/health` | Liveness |
| `/api/v1/health/ready` | Readiness, cần DB |

### Các endpoint tiêu biểu

Các path dưới đây đã gồm prefix; dùng thay tham số `{...}` bằng ID thực.

| Nhóm | Phương thức và path | Quyền/ý nghĩa |
|---|---|---|
| Auth | `POST /api/v1/auth/login` | Đăng nhập, có rate limit |
| Auth | `POST /api/v1/auth/register` | Đăng ký; không cho tự gán admin |
| Auth | `POST /api/v1/auth/recover` | Khôi phục mật khẩu theo contract PKCE |
| Phiên | `GET /api/v1/auth/me` | Hồ sơ/quyền hiện tại |
| Hoạt động | `GET /api/v1/activities` | Danh sách, tìm kiếm, lọc, phân trang |
| Hoạt động | `GET /api/v1/activities/{identifier}` | Chi tiết công khai |
| Hồ sơ | `GET/PATCH /api/v1/me/profile` | Xem/cập nhật hồ sơ cá nhân |
| Đăng ký | `POST /api/v1/activities/{activity_id}/apply` | Volunteer nộp đơn |
| Đăng ký | `GET /api/v1/me/applications` | Đơn của người dùng |
| Đăng ký | `POST /api/v1/me/applications/{application_id}/cancel` | Hủy đơn theo điều kiện |
| Tổ chức | `GET/POST /api/v1/organizer/organization` | Hồ sơ tổ chức/onboarding |
| Organizer | `POST /api/v1/organizer/activities` | Tạo/lưu hoạt động |
| Organizer | `PUT /api/v1/organizer/activities/{activity_id}` | Cập nhật draft/hoạt động |
| Organizer | `GET /api/v1/organizer/applicants` | Ứng viên theo tổ chức, có phân trang |
| Organizer | `POST /api/v1/organizer/applications/{application_id}/review` | Duyệt/từ chối đơn |
| Organizer | `POST /api/v1/organizer/applications/{application_id}/checkin` | Điểm danh/thu hồi theo query contract |
| Chứng nhận | `GET /api/v1/me/certificates` | Danh sách chứng nhận cá nhân |
| Chứng nhận | `GET /api/v1/certificates/{code}/pdf` | Tải PDF có kiểm tra quyền |
| Chứng nhận | `GET /api/v1/certificates/verify/{code}` | Xác minh công khai |
| Thông báo | `GET /api/v1/notifications` | Thông báo có phân trang |
| Admin | `POST /api/v1/admin/organizations/{organization_id}/review` | Duyệt tổ chức |
| Admin | `POST /api/v1/admin/activities/{activity_id}/review` | Duyệt hoạt động |
| Admin | `GET /api/v1/admin/audit-logs` | Nhật ký quản trị |

### Ví dụ chỉ đọc trên PowerShell

```powershell
curl.exe "http://127.0.0.1:8000/api/v1/activities?page=1&limit=6"
curl.exe "http://127.0.0.1:8000/api/v1/health/ready"
```

Envelope thành công gồm `success`, `data`, `message`, `meta`. Lỗi được chuẩn hóa với `error`/`detail` và request ID tùy loại phản hồi. Dùng OpenAPI để xem payload/response cụ thể; upload sử dụng multipart theo endpoint.

Tổng cộng **74 thao tác API** tại lần đối chiếu 01/12/2026, gồm 68 contract cũ và 6 thao tác bổ sung. Handler probe không đưa vào OpenAPI. Module full bị backend chặn 404 khi simple bật. [Toàn bộ API và handler nguồn](docs/04-api-and-routes.md).

## 9. Dữ liệu và luồng nghiệp vụ

### Quan hệ lõi — rút gọn

```mermaid
erDiagram
    PROFILES o|--o| ORGANIZATIONS : owns
    ORGANIZATIONS o|--o{ ACTIVITIES : organizes
    ACTIVITIES ||--o{ ACTIVITY_SCHEDULES : schedules
    PROFILES o|--o{ APPLICATIONS : submits
    ACTIVITIES ||--o{ APPLICATIONS : receives
    APPLICATIONS ||--o| CERTIFICATES : awards
    PROFILES o|--o{ NOTIFICATIONS : receives
    PROFILES o|--o{ AUDIT_LOGS : acts
```

Sơ đồ chỉ tóm tắt quan hệ lõi; bảng/cột/constraint chính xác xem SQL migrations. Nguồn migration khai báo 18 bảng public/private, chưa tính đầy đủ bảng hệ thống Supabase Auth/Storage. Module bị tắt vẫn có thể giữ bảng trong DB.

### Từ đăng ký đến chứng nhận

```mermaid
sequenceDiagram
    actor V as Volunteer
    participant API as FastAPI
    participant DB as PostgreSQL
    actor O as Organizer
    V->>API: Nộp đơn
    API->>DB: Kiểm tra điều kiện và chống trùng
    DB-->>V: Trạng thái chờ duyệt qua API
    O->>API: Duyệt đơn
    API->>DB: Khóa dòng, kiểm tra chỉ tiêu, cập nhật
    O->>API: Điểm danh sau khi tham gia
    API->>DB: Transaction điểm danh + giờ + chứng nhận
    V->>API: Xem/tải chứng nhận
```

Các bất biến: không nộp trùng; duyệt không vượt chỉ tiêu; không thao tác đơn của tổ chức khác; điểm danh và thu hồi phải giữ giờ/chứng nhận nhất quán. PDF đã sinh được tái sử dụng theo trạng thái artifact. ID/mã legacy được bảo toàn qua quy trình import/seed phù hợp.

Seed/import là thao tác riêng có khả năng ghi dữ liệu. Không chạy chỉ để xem README; dùng project thử nghiệm, kiểm tra dry-run và quyền trước. [Luồng nghiệp vụ chi tiết](docs/03-business-flows.md).

## 10. Bảo mật và vận hành

- **Auth:** Supabase quản lý mật khẩu; backend kiểm tra JWT/phiên, quyền server và MFA admin theo cấu hình.
- **Dữ liệu:** runtime role hạn chế quyền, SQL có tham số, transaction/constraint, RLS và tài liệu riêng qua signed URL.
- **Input/upload:** validation server, giới hạn body/file/quota, kiểm tra nội dung và MIME theo dịch vụ upload.
- **Môi trường:** secret chỉ ở backend, env riêng bị Git bỏ qua, HTTPS/CORS/security headers theo môi trường.
- **Phiên trình duyệt:** kiến trúc hiện còn dùng Supabase SDK phía client; chưa phải mô hình token chỉ nằm trong cookie HttpOnly/BFF.
- **Vận hành:** mã backup/monitoring có trong `backend/scripts`; cần đích lưu ngoài hệ thống, lịch chạy và kiểm tra khôi phục thực tế.

Hiện chưa chốt domain production hoặc dịch vụ backup/cảnh báo ngoài máy. Khóa/mật khẩu từng lộ cần chủ tài khoản thu hồi/đổi; kết quả build không chứng minh vấn đề đó đã được xử lý. [Runbook vận hành](ops/README.md).

## 11. Kiểm thử và CI

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
npm --prefix frontend run build
node frontend/scripts/test-mfa-setup.cjs
backend/.venv/Scripts/python.exe -m bandit -r backend/app -ll -ii
```

Trong môi trường CI mới, dependency kiểm thử bổ sung nằm ở `backend/requirements-ci.txt`. Workflow cài chúng trước khi chạy coverage/Bandit.

| Kiểm tra | Ghi nhận gần nhất |
|---|---|
| Offline backend | 112 bài được phát hiện: 110 đạt, 2 integration test Docker opt-in bỏ qua trong lần chạy thường, ngày 01/12/2026 |
| PostgreSQL Docker (tùy chọn) | 2 integration test đã đạt trong đợt kiểm thử riêng trước đó; không dùng Docker trong đợt kiểm thử Supabase thật |
| Frontend build/TypeScript và MFA | Build local sau sửa MFA đạt; 4 kiểm thử logic MFA đạt. Không đồng nghĩa đã nghiệm thu quét QR thật trên điện thoại |
| Bandit | Đạt ngưỡng CI; vẫn có cảnh báo dưới ngưỡng, xem báo cáo |
| SonarQube Cloud | Scan chưa chạy do thiếu cấu hình; không coi là Quality Gate đạt |
| DB/Auth/Storage thật | 34/34 ca luồng lõi đạt; dùng JWT, Auth, PostgreSQL và Storage thật qua FastAPI ASGI. Xem phạm vi và giới hạn tại biên bản 11 |
| Route và Funnel | 23 route tĩnh phản hồi đúng theo simple mode; HTTPS Swagger/readiness 200, Admin anonymous 401, demo-login qua proxy 404 |

[Workflow](.github/workflows/quality.yml) · [Lần chạy CI lịch sử](https://github.com/emHung/WebNhiLun/actions/runs/46297144915) · [Lịch sử Actions](https://github.com/emHung/WebNhiLun/actions) · [Thiết lập SonarQube](ops/sonarqube.md). Số liệu trong bảng là kết quả local được ghi nhận; liên kết CI lịch sử không chứng minh commit mới nhất đã đạt CI.

Các script verify ghi DB/Storage phải chạy ở môi trường thử nghiệm có phạm vi và dữ liệu dọn dẹp rõ ràng. Offline tests không thay thế kiểm thử email, camera QR, đồng thời nhiều người dùng hoặc khôi phục backup.

## 12. Tài liệu và hướng phát triển

| Tài liệu | Mục đích |
|---|---|
| [Mục lục docs](docs/README.md) | Điểm bắt đầu đọc dự án |
| [Kiến trúc](docs/01-system-architecture.md) | Trách nhiệm từng lớp, data flow, simple/full |
| [Cấu trúc mã](docs/02-code-structure.md) | Component, hook, service và cách lần theo chức năng |
| [Nghiệp vụ](docs/03-business-flows.md) | Vai trò, trạng thái và bất biến |
| [API/routes](docs/04-api-and-routes.md) | Endpoint, handler, route và bảng dữ liệu |
| [Local setup](docs/05-local-setup.md) | Cài đặt, BAT, env và chẩn đoán |
| [Báo cáo rà soát](docs/06-review-2026-11-30.md) | Phát hiện, kiểm tra đã chạy và giới hạn |
| [Nghiệm thu Supabase thật](docs/11-supabase-acceptance-2026-12-01.md) | 34 ca kiểm thử, tài khoản demo và chênh lệch với PDF báo cáo |
| [Rà soát và đăng nhập Tailscale](docs/12-system-review-and-tailscale-login.md) | Kết quả build/test/route và luồng đăng nhập trình duyệt |
| [Luồng MFA Admin](docs/13-admin-mfa-flow.md) | Thiết lập QR, xác nhận mã và giới hạn kiểm thử |
| [Backend](backend/README.md) | Hướng dẫn và ghi nhận kỹ thuật bổ trợ |

Ưu tiên tiếp theo: xử lý credential từng lộ; hoàn thiện CN06 đóng/mở lại đăng ký và cập nhật PDF cho đúng công nghệ/schema; kiểm tra các nhánh chưa nghiệm thu trên Supabase; chốt hosting/domain và backup/alert; cân nhắc BFF nếu cần HttpOnly. Luồng lõi đã có 34 ca kiểm thử Supabase thật, nhưng chưa bao phủ mọi chức năng hoặc luồng trình duyệt. Backend đã tách Router → Service → Repository.

Khi góp thay đổi, giữ đúng phạm vi module, không commit credential/dữ liệu riêng, kiểm tra happy path và quyền truy cập, cập nhật tài liệu nếu route/contract đổi. Repository hiện chưa có file LICENSE ở gốc; không mặc định suy ra giấy phép MIT hoặc quyền sử dụng tài sản bên thứ ba.

## 13. Bàn giao backend cho giảng viên

```powershell
.\start.bat
```

`start.bat` mở FastAPI, chờ DB sẵn sàng rồi mở Next.js và **Tailscale Funnel**, tất cả trong một CMD có bảng trạng thái và URL HTTPS `/docs`. Tailscale chưa đăng nhập sẽ mở trình duyệt để bạn đăng nhập; Funnel cần cấp quyền sẽ mở trang xác nhận chính thức, bạn tự xác nhận. Máy đã đăng nhập giữ phiên hiện tại. Dùng `--tailscale-timeout 180` để đặt thời gian chờ hoặc `--local-only` để chạy riêng trên máy. `--check` không mở trình duyệt hoặc dịch vụ. Không chạy thêm `teacher-api.bat --tunnel` khi bảng đã báo Funnel hoạt động. Công cụ không ghi đè Serve/Funnel đang có; Ctrl+C dừng cả hệ thống. Máy phải tiếp tục chạy khi giảng viên kiểm thử. Không ghi địa chỉ máy/tailnet hoặc credential vào Git. Endpoint riêng vẫn cần Bearer token, owner/role và MFA; proxy chặn demo-login. Xem [hướng dẫn Funnel](docs/09-teacher-tunnel.md).

- [Backend ba lớp](docs/07-backend-three-layer.md), [nghiệm thu Supabase thật](docs/11-supabase-acceptance-2026-12-01.md) và [rà soát mới nhất](docs/12-system-review-and-tailscale-login.md). [Báo cáo 10](docs/10-teacher-backend-review-2026-12-01.md) giữ kết quả lịch sử của giai đoạn tách lớp.
- [Collection Postman](docs/api/teacher.postman_collection.json), [environment trống](docs/api/teacher.postman_environment.json), [OpenAPI snapshot](docs/api/openapi.json).
- [Checklist theo vai trò](docs/08-teacher-api-checklist.md) và [ma trận CRUD](docs/api/crud-requirements.md).
- Kiểm tra SQL/transaction độc lập: `backend/.venv/Scripts/python.exe backend/scripts/test_local_postgres.py` (cần Docker).

Không có hard-delete tự do cho audit/chứng nhận/lịch sử và chưa có API đóng tài khoản. Logout kết thúc phiên, không được mô tả thành xóa tài khoản. Dùng phạm vi nghiệp vụ và ma trận rõ ràng khi trình bày với thầy.
