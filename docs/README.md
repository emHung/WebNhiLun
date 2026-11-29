# Tài liệu hệ thống VolunteerHub / NhiLun

Đối chiếu mã nguồn ngày 30/11/2026. Đây là bộ tài liệu hiện hành cho bản `simple`; ảnh trong `screenshots/` là tài liệu tham chiếu cũ, không phải bằng chứng giao diện hiện tại.

| Tài liệu | Nội dung |
|---|---|
| [01-system-architecture.md](01-system-architecture.md) | Kiến trúc, trách nhiệm từng lớp, chế độ simple/full |
| [02-code-structure.md](02-code-structure.md) | Cây thư mục, component, hàm và vị trí cần đọc |
| [03-business-flows.md](03-business-flows.md) | Sáu nhóm nghiệp vụ, vai trò, dữ liệu và trạng thái |
| [04-api-and-routes.md](04-api-and-routes.md) | Danh mục route/frontend và endpoint/backend trích từ mã |
| [05-local-setup.md](05-local-setup.md) | Chạy Windows, thiết lập Supabase, môi trường và xử lý lỗi |
| [06-review-2026-11-30.md](06-review-2026-11-30.md) | Kết quả rà soát, lỗi đã sửa, kiểm thử và giới hạn |

Đọc lần đầu: kiến trúc → cấu trúc → nghiệp vụ → chạy local. Khi sửa một chức năng, tìm endpoint và component tương ứng trong danh mục API rồi kiểm tra quyền ở backend.

Tài liệu bổ trợ: [vận hành](../ops/README.md), [phạm vi rút gọn](../ops/simplified-mode.md), [SonarQube](../ops/sonarqube.md), [backend](../backend/README.md). Các kết quả nghiệm thu cũ trong tài liệu khác không thay thế kết quả kiểm tra hiện tại.
