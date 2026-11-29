# VolunteerHub / NhiLun

Website kết nối hoạt động tình nguyện với ba vai trò Volunteer, Organizer và Admin. Stack hiện tại: **Next.js 15.5.28 + TypeScript**, **FastAPI**, **Supabase Auth/PostgreSQL/Storage**.

## Tài liệu

[docs/README.md](docs/README.md) là điểm bắt đầu: kiến trúc, cây thư mục, sáu nhóm nghiệp vụ, route/API, thiết lập local và kết quả rà soát ngày 30/11/2026.

## Phạm vi

`APP_MODE=simple` và `NEXT_PUBLIC_APP_MODE=simple` là mặc định: tài khoản/hồ sơ; tổ chức/kiểm duyệt; hoạt động; đơn đăng ký; điểm danh/giờ/chứng nhận; quản trị/audit. Thông báo cơ bản vẫn giữ.

Stories, yêu thích, tài liệu cá nhân, theme và Realtime toàn cục nằm ngoài simple. Lịch riêng chuyển về dashboard. Mã và dữ liệu mở rộng được giữ; đặt cả hai mode thành `full`, build lại frontend và khởi động lại để khôi phục.

## Windows

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
start.bat
```

`start.bat --check` kiểm tra cấu hình. `start.bat --setup-only` mở thiết lập Supabase: đăng nhập CLI, chọn project, lấy key, nhập DB ẩn, kiểm tra rồi lưu env. Tạo project mới chuyển sang Dashboard để bạn xem chi phí; script không tự tạo cloud resource, migration hoặc seed. Project cần schema và tài khoản hạn chế quyền `volunteerhub_api` trước khi kết nối.

Xem [hướng dẫn local](docs/05-local-setup.md). Không commit env thật, mật khẩu, token, URI DB thật, backup hoặc log. Frontend chỉ dùng URL/Publishable Key; Secret Key nằm ở backend. Demo mặc định tắt.

## Kiểm tra

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
npm --prefix frontend run build
backend/.venv/Scripts/python.exe -m bandit -r backend/app -ll -ii
```

CI: `.github/workflows/quality.yml`. SonarQube Cloud cần tài khoản/project/token riêng; bị bỏ qua không có nghĩa Quality Gate đã đạt. [Kết quả rà soát](docs/06-review-2026-11-30.md) phân biệt kiểm thử offline với nghiệm thu dữ liệu thật và các việc còn cần trước production.
