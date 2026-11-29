# Bản rút gọn theo 6 module

## Phạm vi đã chọn

1. Tài khoản và hồ sơ cơ bản.
2. Đăng ký và kiểm duyệt tổ chức.
3. Soạn, kiểm duyệt, tra cứu hoạt động.
4. Nộp, hủy và xét duyệt đơn; kiểm soát chỉ tiêu.
5. Điểm danh, giờ đóng góp và chứng nhận.
6. Quản trị kiểm duyệt và nhật ký.

Thông báo cơ bản được giữ để người dùng biết kết quả. Lịch riêng chuyển về danh sách đơn có ngày hoạt động. Stories, yêu thích, tài liệu cá nhân, theme tùy biến, cấp bậc, dashboard nhiều biểu đồ và Realtime toàn hệ thống được để ngoài bản rút gọn. Hồ sơ minh chứng tổ chức và tệp chứng nhận vẫn hoạt động.

## Ranh giới triển khai

Frontend quyết định menu và màn hình; middleware chặn trang của module tắt. Backend chặn API của module tắt trước khi truy cập DB. Không thay schema, xóa bản ghi, xóa bucket hoặc thu hồi các quyền cần cho nghiệp vụ lõi. Các quy tắc xác thực, MFA, quyền sở hữu, chỉ tiêu và transaction giữ nguyên.

`NEXT_PUBLIC_APP_MODE=simple` ở frontend và `APP_MODE=simple` ở backend là mặc định. Muốn khôi phục đầy đủ, đặt cả hai thành `full`, build lại frontend và khởi động lại backend. Hai cấu hình phải cùng giá trị. Không bật lại riêng frontend vì API vẫn chặn nếu backend đang simple.

## Kiến trúc để học

Next.js hiển thị và nhận thao tác -> FastAPI kiểm tra quyền và xử lý -> PostgreSQL lưu dữ liệu. Supabase Auth xác thực tài khoản; Storage lưu ảnh, minh chứng tổ chức và PDF. Một ứng dụng backend, không chia microservice.

Màn hình mới đặt tại `frontend/components/simple/`; thành phần dùng chung đặt tại `frontend/components/portal/`. Chính sách phạm vi đặt tại `frontend/lib/product-scope.ts` và `backend/app/core/product_scope.py`. Component phiên bản đầy đủ được giữ để khôi phục. Việc tách toàn bộ API thành router/service là công việc riêng, không cần cho thay đổi phạm vi này.

## Lưu ý kiểm tra

Kiểm tra API tắt trả 404, API lõi vẫn được chuyển tiếp và mode full khôi phục được. Kiểm tra build hai mode. Không chạy script seed/migration hoặc test ghi Supabase production để kiểm tra phạm vi. Các script kiểm thử Stories/tài liệu cũ cần môi trường full; không sửa kỳ vọng thành thành công giả trong simple.

## Kết quả kiểm tra và giới hạn

- 27 kiểm thử offline đạt, gồm chặn API phụ và khôi phục API ở mode full.
- Build Next.js ở cả mode full và simple đạt; kết quả build cuối là simple.
- Bandit đạt ngưỡng CI (severity medium trở lên và confidence medium trở lên). Vẫn có 2 cảnh báo low và 9 cảnh báo medium/confidence low; không coi đây là bằng chứng hệ thống không còn rủi ro.
- Webpack có cảnh báo kích thước chuỗi trong cache; không chặn build và chưa được xử lý trong thay đổi phạm vi này.
- Đã mở trang chủ rút gọn trong trình duyệt và xác nhận Stories bị chặn.
- Môi trường kiểm tra chưa phân giải được hostname DB Supabase; chưa xác nhận luồng đăng nhập, ghi dữ liệu, xét duyệt và điểm danh trên DB thật. Trang chủ QA cũng thiếu backend ở địa chỉ rewrite nên tải hoạt động báo lỗi.
- Không có migration, seed hay xóa dữ liệu.

Khi bỏ Realtime toàn hệ thống, thay đổi từ tài khoản khác xuất hiện sau khi tải lại trang. Danh sách hoạt động của tôi có nút làm mới riêng cho đơn và giờ đóng góp. Các thao tác của chính người dùng vẫn kích hoạt cơ chế làm mới dữ liệu liên quan hiện có.

Bản này giảm phạm vi giao diện và số truy vấn ở các màn hình rút gọn. Chưa chứng minh giảm kích thước JavaScript; mã giao diện đầy đủ vẫn được giữ để khôi phục. Các route phụ vẫn có trong kết quả build nhưng middleware chặn truy cập ở mode simple.
