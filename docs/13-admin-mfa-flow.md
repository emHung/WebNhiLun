# Trang MFA Admin — 01/12/2026

## Hiện tượng và phân biệt

Ảnh phản ánh trang MFA ở trạng thái chưa liên kết ứng dụng tạo mã. Nút “Thiết lập ứng dụng xác thực” là bước tiếp theo, không phải đã gửi mã qua email. API quản trị trả 403 trước khi có AAL2 là hành vi bảo vệ có chủ đích; không tắt MFA để bỏ qua.

Mã cũ thiếu class nút cơ sở nên nút nhỏ/khó nhận biết. Lỗi từ listFactors trong bước tải trang chưa được xử lý, có thể hiển thị màn hình thiết lập thay vì báo lỗi. Khi thiết lập lại, mã cũ xóa mọi TOTP chưa xác minh, kể cả cấu hình mang tên ứng dụng khác.

## Thay đổi

- Bố cục có chỉ dẫn ba bước, nút rõ ràng, trạng thái tải và thử lại khi lấy cấu hình thất bại.
- QR được tạo PNG ngay trên trình duyệt, chỉ giữ trong state; không tải URI/QR/secret lên dịch vụ ngoài hoặc ghi log.
- Dùng lại TOTP đã xác minh. Khi người dùng bấm thiết lập, chỉ thay cấu hình TOTP chưa xác minh có friendly_name NhiLun; giữ nguyên cấu hình khác.
- Tài khoản đã liên kết hiển thị ô nhập mã từ ứng dụng; tài khoản mới hiển thị QR rồi ô nhập mã.
- Sau challengeAndVerify, kiểm tra auth/me xác nhận backend không còn requires_mfa trước khi chuyển dashboard. Giữ nguyên bảo vệ AAL2/role phía backend.
- Không tự đăng ký, xóa hoặc khôi phục MFA của tài khoản Admin thật trong đợt sửa này.

## Kiểm tra

`node frontend/scripts/test-mfa-setup.cjs`: 4 ca đạt, gồm lỗi tải factors, giữ cấu hình đã xác minh, không xóa factor ứng dụng khác và dừng khi dọn cấu hình cũ thất bại. Workflow frontend chạy thêm bộ kiểm tra này.

Build Next.js/TypeScript được chạy lại. Kiểm thử backend trước đây xác nhận Admin AAL1 bị chặn, AAL2 được phép, nhưng không thay thế việc người dùng quét QR và nhập mã trên trang vừa sửa.

## Cách sử dụng

Mở trang MFA, bấm **Thiết lập ứng dụng xác thực**, quét QR bằng ứng dụng Authenticator rồi nhập mã 6 số. Nếu đã liên kết từ trước, dùng mã trong ứng dụng hiện có. Không gửi QR, mã OTP hoặc secret vào chat. Nếu mất ứng dụng, cần quy trình khôi phục bởi chủ tài khoản; không tự bỏ MFA.
