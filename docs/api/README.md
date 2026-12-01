# Bàn giao API cho giảng viên

Bộ này được sinh từ `app.main.app.openapi()` của mã local, không khởi động server, không kết nối DB, không đọc `.env` riêng. Snapshot mô tả hợp đồng route; không chứng minh staging đã triển khai hoặc nghiệp vụ đã chạy thành công.

## File và cách xuất lại

- `teacher.postman_collection.json`: Postman Collection v2.1, nhóm theo tag OpenAPI, đủ từng cặp method/path.
- `teacher.postman_environment.json`: mẫu môi trường, toàn bộ giá trị rỗng, không có tài khoản hay token.
- `openapi.json`: snapshot schema thực tế.
- `endpoint-inventory.md`: danh mục và số operation của lần xuất cuối.
- `crud-requirements.md`: đối chiếu CRUD và các giới hạn nghiệp vụ.
- `../08-teacher-api-checklist.md`: thứ tự kiểm thử thủ công trên staging.

PowerShell, từ thư mục gốc dự án:

```powershell
$env:PYTHONPATH = 'backend'
& backend/.venv/Scripts/python.exe scripts/export_teacher_api.py
& backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -p test_postman_export.py -v
```

Chạy lại sau khi refactor route kết thúc. Không khóa số endpoint trong test: test so sánh chính xác collection với schema local mỗi lần chạy. Hợp đồng trước đợt bổ sung là 68 operation; xem inventory để biết số hiện tại. `--output` cho phép xuất ra thư mục local khác. Script không seed, không gửi HTTP, không mở tunnel hay thay đổi backend.

Khi kiểm tra bằng Python hiện tại trên Windows có hai DeprecationWarning từ `backend/app/main.py`: WindowsSelectorEventLoopPolicy và set_event_loop_policy sẽ bị loại bỏ ở Python 3.16. Chúng không làm thất bại exporter/test; việc sửa thuộc đợt refactor backend, ngoài phạm vi bộ bàn giao này.

## Import và biến riêng

Import collection và environment vào Postman có hỗ trợ `pm.execution.skipRequest()`. Tạo bản environment riêng cho staging; đặt `baseUrl` là gốc API được cấp, không thêm `/api/v1` vì request đã có prefix. Điền `accessToken`, `volunteerToken`, `organizerToken`, `adminToken` theo tài khoản được cấp; giữ giá trị ở môi trường riêng, không sync/chia sẻ/export các giá trị này. Không có thông tin đăng nhập mẫu.

Đường dẫn `/admin/` dùng `adminToken`, `/organizer/` dùng `organizerToken`, `/me/` và nộp đơn dùng `volunteerToken`; route dùng chung dùng `accessToken`. Đây là tiện ích chọn token, không thay thế quyền backend. Đăng ký tổ chức có thể cần token volunteer mới: đổi bearer riêng cho request đó theo trạng thái tài khoản. Login/register/recover dùng noauth.

Điền ID thật của dữ liệu thử được cấp vào biến path/query. Query không bắt buộc được tắt mặc định. Chọn file thủ công ở multipart; collection không nhúng file hoặc đường dẫn máy cá nhân. Ví dụ JSON lấy từ schema/default/enum; phải sửa theo dữ liệu staging, đặc biệt ngày tương lai, hạn đăng ký, URL ảnh, UUID và dữ liệu đúng nghiệp vụ. Đây không phải bộ fixture tự chạy; pattern/validator tùy chỉnh có thể đòi hỏi chỉnh ví dụ.

## Chặn ghi ngoài ý muốn

Mọi POST/PUT/PATCH/DELETE và `GET /api/v1/certificates/{code}/pdf` bị bỏ qua mặc định. Route PDF có thể upload cache và ghi metadata vào DB nên cũng cần mở quyền riêng, dù dùng GET. Chỉ mở một request sau khi đã đọc tác động: đặt biến riêng `allowRequest` đúng toàn bộ tên request, ví dụ `PATCH /api/v1/me/applications/{application_id}` hoặc `GET /api/v1/certificates/{code}/pdf`, rồi dùng **Send** cho request đó; xóa biến ngay sau khi chạy. Giữ nguyên `{application_id}` hoặc `{code}` trong allowRequest, không thay bằng ID/code thật: dùng đúng tên hiển thị. Không dùng Collection Runner/Newman/monitor cho cả bộ, kể cả khi đã cấp quyền một request. Các GET khác vẫn có thể gọi DB khi gửi đến staging. Không có seed tự động hay chuỗi tự chuyển request.

## Xác thực và response

Login và register trả JSON thô từ provider, không có envelope `success/data`; recover hiện trả `{}` sau khi provider xử lý thành công. Không coi đăng ký thành công là đã có session: còn xác minh email/CAPTCHA/PKCE tùy cấu hình. Điền `email`, `password`, `captcha_token`, `code_challenge` ở môi trường riêng; tự tạo PKCE hợp lệ bằng luồng được cấp, không dùng chuỗi ví dụ. Không chia sẻ response login, refresh token hay collection run chứa dữ liệu cá nhân.

`POST /api/v1/auth/logout` đã có trong hợp đồng hiện tại và cũng cần allowRequest đúng tên. Logout kết thúc phiên theo nghiệp vụ xác thực; không phải xóa hay vô hiệu hóa tài khoản. Chưa có API deactivate hoặc DELETE account/profile.

Tùy chọn: đặt `captureLoginAs` thành `volunteer`, `organizer` hoặc `admin` khi chạy login cho đúng tài khoản. Script chỉ đọc `access_token` cấp cao nhất và đặt token vai trò bằng `pm.variables.set` (local, trong phạm vi lần chạy), không log hoặc ghi environment/global/collection. Giá trị có thể hết phạm vi sau Send; cách dùng lâu hơn là tự điền token vào private environment. Không có tự refresh token hoặc ghi token dùng chung.

Response tests đòi đúng success status khai báo trên từng route (không chấp nhận 401/403/404/409 như thành công), JSON khi phù hợp, body rỗng cho 204, Content-Type và kích thước tải về cho CSV/PDF. Routes streaming có thể khai báo JSON chung trong OpenAPI; collection dùng media thực tế từ implementation CSV/PDF. Kiểm thử lỗi cần tự đối chiếu expected status theo checklist; assertion success sẽ đỏ có chủ đích. Test xuất file không thay thế kiểm thử nghiệp vụ hoặc kiểm định chuẩn Postman bằng ứng dụng thực tế.

Một số route vẫn có trong OpenAPI nhưng bị chặn 404 khi `APP_MODE=simple`: stories, admin stories/themes, favorites, story-likes và documents. Chỉ kiểm thử chúng khi staging được cấp ở full mode; không thay mode tự ý. Demo login không phải luồng bàn giao tài khoản và có thể bị tắt.
