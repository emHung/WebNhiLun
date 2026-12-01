# Vai trò và sáu nhóm nghiệp vụ

## Quyền sử dụng

| Vai trò | Phạm vi |
|---|---|
| Khách | Trang chủ, tra cứu/chi tiết hoạt động, xác minh chứng nhận, đăng nhập/đăng ký |
| Volunteer | Hồ sơ, nộp/hủy đơn cá nhân, thông báo, chứng nhận và giờ đóng góp |
| Organizer | Hồ sơ tổ chức, soạn hoạt động, xét duyệt ứng viên thuộc tổ chức, CSV và điểm danh |
| Admin | Duyệt tổ chức/hoạt động, số liệu quản trị, audit; thao tác admin theo yêu cầu MFA |

Đăng ký client không cho tự gán admin. Quyền organizer chỉ có theo luồng hồ sơ tổ chức; frontend không quyết định quyền backend.

## 1. Tài khoản và hồ sơ

Đăng ký/đăng nhập → Supabase Auth → SDK quản lý phiên → middleware Next.js → FastAPI kiểm tra JWT, phiên và hồ sơ → chuyển dashboard đúng vai trò. Hồ sơ simple chỉ sửa thông tin cơ bản; dữ liệu mở rộng vẫn giữ trong DB. Quên mật khẩu cần email và PKCE; luồng email thật cần nghiệm thu riêng.

API `POST /auth/logout` kết thúc phiên hiện tại qua Supabase, không xóa tài khoản hoặc dữ liệu lịch sử. Sau khi gọi từ Postman, client phải bỏ token cục bộ; trong ứng dụng SDK vẫn quản lý phần phiên trình duyệt.

## 2. Tổ chức

Volunteer nộp hồ sơ tổ chức → trạng thái chờ → Admin xem minh chứng qua signed URL và duyệt/từ chối → quyền/hồ sơ được cập nhật theo quyết định. Tệp tổ chức ở bucket riêng, không đưa URL công khai dài hạn cho tài liệu nhạy cảm.

Chủ hồ sơ được PATCH khi pending/rejected và gửi lại pending; không được tự sửa owner/status/verified. Có thể DELETE rút hồ sơ chưa duyệt, chưa có hoạt động; API trả vai trò về volunteer. Tổ chức đã duyệt/có lịch sử không hard-delete. Organizer pending có thể quản lý hồ sơ/draft, nhưng service chặn xét duyệt ứng viên và điểm danh đến khi approved.

## 3. Hoạt động

Organizer soạn một form → lưu draft → tải banner nếu có → gửi duyệt (`publish`) → Admin duyệt → hoạt động đủ điều kiện mới công khai. Draft có idempotency key để tránh tạo trùng khi gửi lại. Sửa draft ở simple giữ các trường mở rộng mà form không hiển thị.

Cho phép sửa hoạt động rejected rồi gửi duyệt lại. DELETE chỉ áp dụng draft/rejected thuộc tổ chức của người gọi, không có đơn/chứng nhận; không hard-delete hoạt động công khai có lịch sử.

## 4. Đơn đăng ký

Volunteer xem điều kiện/ngày/sức chứa → nộp đơn → pending → Organizer approved hoặc rejected. Người dùng có thể hủy trong điều kiện API cho phép; bản ghi lịch sử và đã điểm danh có hạn chế riêng. Unique index trên đơn đang hoạt động chống đơn trùng. Duyệt đơn khóa dữ liệu và kiểm tra chỉ tiêu trong transaction để tránh vượt sức chứa khi thao tác đồng thời.

Unique index thực tế áp dụng cho đơn đang hoạt động, cho phép nộp lại theo điều kiện sau cancelled/rejected. PATCH chỉ sửa ca/kỹ năng/kinh nghiệm của đơn pending chính chủ, còn trong thời gian đăng ký. DELETE là hủy nghiệp vụ, tương đương POST cancel, không xóa hàng và lịch sử.

## 5. Điểm danh, giờ và chứng nhận

Đơn được duyệt → Organizer xác nhận tham gia bằng thao tác/QR → transaction cập nhật điểm danh, chứng nhận và giờ → Volunteer xem/tải PDF. Thu hồi điểm danh phải rút chứng nhận/giờ liên quan. PDF được lưu để dùng lại, không upload lại vô điều kiện mỗi lần tải. Xác minh mã chứng nhận là endpoint công khai có giới hạn tần suất.

## 6. Quản trị và audit

Admin xem tổ chức/hoạt động chờ, ra quyết định, xem/xuất nhật ký. Audit gắn hành động, tài nguyên và người thao tác; không phải nơi lưu token hoặc mật khẩu. Menu admin bị ẩn chưa đủ: API vẫn kiểm tra vai trò, MFA và quyền tài nguyên.

## Dữ liệu liên quan

Luồng lõi dùng `profiles`, `organizations`, `activities`, `activity_schedules`, `applications`, `certificates`, `notifications`, `audit_logs`, `categories`. ID legacy được giữ ở các trường/mã tương ứng qua script seed/import; dữ liệu thực vẫn do PostgreSQL làm nguồn chính.

Các bảng mở rộng gồm favorites, themes, site content, stories, likes và tài liệu cá nhân; simple không xóa chúng. Các bảng private phục vụ phiên/rate limit, cùng change events cho chế độ đầy đủ, không phải danh sách nghiệp vụ bổ sung cho người dùng.

## Điều kiện không được phá vỡ

- Không duyệt vượt chỉ tiêu, không nộp trùng, không cho người ngoài tổ chức duyệt/điểm danh đơn.
- Không cấp quyền admin từ metadata client; không tin trạng thái do client gửi.
- Giờ/chứng nhận phải nhất quán khi điểm danh và thu hồi.
- Danh sách ứng viên, thông báo và Stories có phân trang; giới hạn server được kiểm tra bằng schema/query constraints.
- Không chạy kiểm thử ghi dữ liệu trên project thật chỉ để nghiệm thu tài liệu; dùng môi trường riêng và quy trình dọn dữ liệu.
