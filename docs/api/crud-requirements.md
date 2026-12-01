# Đối chiếu yêu cầu CRUD

Nguồn đối chiếu: `backend/app/routers/*`, `app/auth_routes.py`, schema và service hiện tại, cùng `openapi.json` đi kèm. Đây là giới hạn API/ nghiệp vụ, không phải kết luận tuân thủ pháp luật. Các thao tác hợp lệ phải giữ ownership, quyền và lịch sử; CRUD không đồng nghĩa luôn cho hard delete.

| Đối tượng | Thao tác hiện có và ràng buộc | Khoảng trống / phương án nghiệp vụ |
| --- | --- | --- |
| Tài khoản / profile | Register, login, recover, POST `/api/v1/auth/logout`; GET/PATCH profile, upload avatar | Logout kết thúc phiên, không xóa hoặc vô hiệu hóa tài khoản. Chưa có endpoint deactivate hoặc DELETE profile/account. Không đánh dấu đã đủ CRUD tài khoản; yêu cầu xóa/vô hiệu hóa cần quy trình được duyệt, chưa có API thay thế. |
| Tổ chức | POST/GET; PATCH `organizer/organization` dùng OrganizationUpdate cho pending/rejected và gửi lại pending | DELETE chỉ pending/rejected và chưa có hoạt động; trả JSON 200, khôi phục vai trò volunteer. Không xóa tổ chức đã duyệt/có lịch sử. Không có chỉnh sửa tự do cho tổ chức đã duyệt; admin review là quyết định nghiệp vụ, không thay thế cập nhật hồ sơ. |
| Hoạt động | POST/GET/PUT theo quyền organizer; admin duyệt | DELETE bản draft/rejected thuộc chủ sở hữu, không có lịch sử liên quan. Không có hard delete hoạt động đã được sử dụng. PUT dùng schema tạo, không phải PATCH từng trường. |
| Đơn đăng ký | POST apply, GET danh sách; PATCH ApplicationUpdate chỉ đơn pending của mình, chưa checked-in/lịch sử và còn mở đăng ký | DELETE cùng đường dẫn là alias của POST cancel, trả JSON status cancelled, không xóa hàng. Hủy chỉ pending/approved, chưa hoàn thành/lịch sử. Review và check-in là chuyển trạng thái có quyền, không phải CRUD tùy ý. |
| Audit | GET và CSV export theo quyền admin; ghi từ nghiệp vụ | Append-only: không cung cấp API sửa/xóa/tạo log tùy ý. Đây là lựa chọn bảo toàn truy vết, không phải thiếu endpoint cần bổ sung máy móc. |
| Chứng nhận | GET danh sách, verify và PDF; sinh từ kết quả điểm danh | Tài nguyên dẫn xuất, không có POST/PATCH/DELETE công khai. Điều chỉnh bằng nghiệp vụ điểm danh được phép; phải kiểm tra ảnh hưởng điểm/giờ/chứng nhận, không sửa trực tiếp giấy chứng nhận. |
| Thông báo | GET và cập nhật trạng thái đọc, đọc tất cả | Không có tạo/xóa tùy ý cho người dùng. Thông báo phát sinh từ nghiệp vụ. |
| Favorites / story likes | Thêm/bỏ yêu thích, like theo operation thực tế | Quan hệ người dùng–nội dung; không cần CRUD đối tượng độc lập; có giới hạn simple mode. |
| Stories | Danh sách, tạo, upload ảnh, like; admin xem/xóa | Chưa có API sửa bài viết; xóa do admin không thay thế quản lý bài của tác giả. Full mode mới mở. |
| Themes | GET, POST, PUT, activate theo quyền admin | Chưa có DELETE; deactivate không có endpoint riêng. Activate là lựa chọn theme đang dùng, không phải xóa. Full mode mới mở admin themes. |
| Documents / uploads | Tạo/upload, đọc danh sách hoặc signed URL tùy loại | Chưa có API sửa/xóa tổng quát; signed URL có thời hạn, không phải URL công khai bền vững. Documents cá nhân bị chặn ở simple mode. |
| Site content / metrics / filters / health | Đọc và quan sát | Không có CRUD quản trị site content trong hợp đồng hiện tại. Metrics/filters/health là tài nguyên đọc/ dẫn xuất. |

Nếu rubric bắt buộc CRUD đầy đủ cho từng đối tượng, phải ghi nhận các khoảng trống trên và xin chốt phạm vi, thay vì bịa route hoặc gọi cancellation là hard delete. Alias cancellation tính là hai operation HTTP nhưng một nghiệp vụ. Kiểm tra toàn bộ route thực tế trong inventory sau mỗi lần tái xuất.
