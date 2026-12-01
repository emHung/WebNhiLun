# Rà soát hệ thống và đăng nhập Tailscale — 01/12/2026

## Luồng start.bat hiện tại

1. Kiểm tra env, dependency và cổng. Thiếu cấu hình Supabase thì dùng wizard hiện có.
2. Tailscale chưa cài: dừng với hướng dẫn. Daemon không phản hồi: dừng có thông báo, không phát lại chẩn đoán thô.
3. Đã kết nối: dùng phiên hiện tại. Chưa đăng nhập: chạy CLI login có timeout, mở URL đăng nhập chính thức trong trình duyệt, chờ người dùng đăng nhập. Đang ngắt kết nối: thử `up` không có `--reset`, không tự bổ sung cấu hình mạng để vượt lỗi.
4. Giữ nguyên cấu hình Serve/Funnel có sẵn; không ghi đè hoặc reset.
5. Khởi động API, chờ DB readiness; mở Next.js và kiểm tra trang chủ; mở proxy/Funnel.
6. Nếu CLI yêu cầu cấp quyền Funnel, mở URL chính thức do CLI cung cấp. Người dùng tự xem và xác nhận. CMD hiển thị trạng thái chờ trình duyệt; công cụ không sửa ACL hay tự nhấn xác nhận.
7. Hiển thị bảng dịch vụ và Swagger công khai trong một CMD. Ctrl+C dừng các tiến trình do launcher tạo.

`--tailscale-timeout` mặc định 180 giây, cho phép 10–900 giây. `--ready-timeout` vẫn dùng cho readiness dịch vụ. `--local-only` không đăng nhập hoặc mở Funnel. `start.bat --check` không mở trình duyệt, không khởi động dịch vụ.

Chỉ mở URL HTTPS tại `login.tailscale.com` cho các đường đăng nhập/cấp quyền phù hợp; loại bỏ URL giả mạo, port lạ và credential trong URL. Không in hoặc lưu URL đăng nhập chứa mã tạm. Không tự đăng xuất tài khoản hiện có để kiểm thử.

## Kiểm tra đã chạy

- 112 kiểm thử được phát hiện: **110 đạt**, 2 kiểm thử PostgreSQL Docker opt-in bỏ qua. Không khởi động Docker trong đợt này.
- Các nhánh đăng nhập, chưa đăng nhập, hủy, hết thời gian chờ, daemon lỗi, URL không tin cậy và giữ route đã có được kiểm thử mô phỏng; không đăng xuất Tailscale thật của chủ máy.
- Chạy launcher thật với phiên Tailscale đã kết nối, xác nhận bảng báo API/DB/web/Funnel sẵn sàng. Có quản lý và dọn tiến trình chạy thử.
- Build Next.js/TypeScript đạt. Bandit đạt ngưỡng severity-medium/confidence-medium; còn 2 finding low và 9 medium/confidence-low, không phải khẳng định không còn rủi ro.
- Kiểm tra 23 route tĩnh qua HTTP anonymous, phân biệt redirect đăng nhập và 404 có chủ đích ở `simple`. Kết quả tại [route-smoke-results.json](route-smoke-results.json).
- Kiểm tra Funnel: Swagger/readiness 200, Admin không token 401, demo-login một chạm 404.

## Giới hạn và việc còn lại

Không xem HTTP 200/307 là bằng chứng giao diện giống HTML hoặc nghiệp vụ của ba vai trò đã được chạy qua trình duyệt. Bằng chứng 34 ca trên Supabase thật và giới hạn từng nhóm xem [biên bản nghiệm thu](11-supabase-acceptance-2026-12-01.md).

CN06 trong báo cáo còn thiếu API organizer đóng/mở lại đăng ký đã công bố; PDF còn khác công nghệ và schema thực. Các phần này chưa được sửa trong đợt cập nhật khởi động Tailscale. Chưa nghiệm thu camera QR, mọi quyền theo ID, gửi email, tải đồng thời nhiều người dùng hoặc phục hồi backup. Giữ nguyên MFA/JWT và giới hạn quyền hiện tại.
