# Tài liệu hệ thống VolunteerHub / NhiLun

Đối chiếu mã nguồn ngày 01/12/2026. Đây là bộ tài liệu hiện hành cho bản `simple`; ảnh trong `screenshots/` là tài liệu tham chiếu cũ, không phải bằng chứng giao diện hiện tại.

| Tài liệu | Nội dung |
|---|---|
| [01-system-architecture.md](01-system-architecture.md) | Kiến trúc, trách nhiệm từng lớp, chế độ simple/full |
| [02-code-structure.md](02-code-structure.md) | Cây thư mục, component, hàm và vị trí cần đọc |
| [03-business-flows.md](03-business-flows.md) | Sáu nhóm nghiệp vụ, vai trò, dữ liệu và trạng thái |
| [04-api-and-routes.md](04-api-and-routes.md) | Danh mục route/frontend và endpoint/backend trích từ mã |
| [05-local-setup.md](05-local-setup.md) | Chạy Windows, thiết lập Supabase, môi trường và xử lý lỗi |
| [06-review-2026-11-30.md](06-review-2026-11-30.md) | Kết quả rà soát, lỗi đã sửa, kiểm thử và giới hạn |
| [07-backend-three-layer.md](07-backend-three-layer.md) | Router → Service → Repository, contract và CRUD an toàn |
| [08-teacher-api-checklist.md](08-teacher-api-checklist.md) | Kịch bản kiểm thử thủ công theo vai trò |
| [09-teacher-tunnel.md](09-teacher-tunnel.md) | Chạy API qua HTTPS tunnel và đóng đường bàn giao |
| [10-teacher-backend-review-2026-12-01.md](10-teacher-backend-review-2026-12-01.md) | Lịch sử nâng cấp backend; kết quả hiện tại xem 11–13 |
| [11-supabase-acceptance-2026-12-01.md](11-supabase-acceptance-2026-12-01.md) | 34 ca trên Supabase thật, đối chiếu PDF CN01–CN08 và bàn giao demo |
| [12-system-review-and-tailscale-login.md](12-system-review-and-tailscale-login.md) | Rà soát build/test/route và tự mở trình duyệt đăng nhập Tailscale/Funnel |
| [13-admin-mfa-flow.md](13-admin-mfa-flow.md) | Thiết lập QR, xác nhận mã và giới hạn nghiệm thu MFA |
| [api/README.md](api/README.md) | OpenAPI, Postman collection/environment và ma trận CRUD |

Đọc lần đầu: kiến trúc → cấu trúc → nghiệp vụ → chạy local. Khi sửa một chức năng, tìm endpoint và component tương ứng trong danh mục API rồi kiểm tra quyền ở backend.

Kết quả mới nhất ghi nhận ngày 01/12/2026: 112 kiểm thử backend được phát hiện, 110 đạt và 2 Docker opt-in bỏ qua; 4 kiểm thử logic MFA đạt; build frontend đạt. Luồng Supabase thật có 34 ca đạt, tách biệt với kiểm thử mô phỏng/local. Dùng tài liệu 11 cho phạm vi nghiệm thu, 12 cho khởi động/rà soát và 13 cho MFA; không cộng các số liệu khác loại thành một chỉ số bao phủ toàn hệ thống. CN06 đóng/mở lại đăng ký và các chênh lệch PDF vẫn chưa hoàn thiện.

Tài liệu bổ trợ: [vận hành](../ops/README.md), [phạm vi rút gọn](../ops/simplified-mode.md), [SonarQube](../ops/sonarqube.md), [backend](../backend/README.md). Các kết quả nghiệm thu cũ trong tài liệu khác không thay thế kết quả kiểm tra hiện tại.
