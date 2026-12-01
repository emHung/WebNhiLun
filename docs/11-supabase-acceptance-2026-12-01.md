# Biên bản kiểm thử Supabase và đối chiếu báo cáo — 01/12/2026

## Môi trường và cách kiểm tra

Dùng project Supabase hiện cấu hình trong backend, đã xác nhận ở Dashboard là project `test1`, đang hoạt động. Đây không phải project cũ `WebTinhNguyen`. Không thay URL/env, schema, mật khẩu hoặc MFA tài khoản demo. Kết nối quản trị cũ trỏ sai project được phát hiện và không dùng tiếp; lần thử đầu cập nhật 0 dòng và dừng tại kiểm tra quyền, không được tính là đạt.

Tạo ba tài khoản QA riêng có tiền tố `accept-`, dùng JWT thật của Supabase Auth. Chỉ tài khoản Admin QA được cấp quyền Admin và xác minh TOTP; không thay MFA Admin demo. FastAPI chạy trực tiếp bằng HTTPX ASGI transport, dùng router/dependency thật, PostgreSQL và Storage thật; không override xác thực, không dùng Docker. Đây là nghiệm thu API/nghiệp vụ, không thay thế kiểm thử trình duyệt hoặc thiết bị của giảng viên.

Kết quả máy đọc được: [acceptance-results.json](acceptance-results.json). Run đạt: `accept-7dddd995d68b`. **34/34 ca HTTP đạt**; kiểm tra thêm chữ ký `%PDF` và byte PDF tải lại trùng nhau.

## Kết quả theo nhóm

| Nhóm | Bằng chứng |
|---|---|
| Kết nối | DB readiness 200 |
| Phân quyền | Anonymous vào Admin 401, TNV vào Admin 403, Admin AAL1 403, Admin AAL2 200 |
| Danh tính | auth/me của ba vai trò trả 200 |
| Hồ sơ | PATCH và GET hồ sơ QA 200 |
| Tổ chức | Tạo 201, sửa pending 200, Admin duyệt 200 |
| Hoạt động | Tạo draft 201, sửa/gửi duyệt 200, Admin duyệt 200, công khai GET 200 |
| Đơn | Apply 201, trùng 409, sửa pending 200, duyệt 200, DELETE theo nghĩa hủy 200 |
| Điểm danh | Check-in 200, chứng nhận xác minh 200, thu hồi check-in 200 |
| PDF và Storage | PDF trả 200 và đúng định dạng; tải lại 200 với cùng bytes; avatar PNG upload 200 |
| Phiên | Ba logout đều 200, token cũ gọi auth/me đều 401 |

Chưa kiểm thử trong run này: gửi email đăng ký/quên mật khẩu, QR bằng camera, Realtime trình duyệt, tải nhiều người đồng thời, CSV nội dung, quyền mọi tài nguyên/IDOR, và toàn bộ module full. Bài kiểm tra DELETE draft/rút hồ sơ pending trước đó mới có bằng chứng DB Docker, chưa được chạy lại trên Supabase trong run 34 ca. Không mô tả thành mọi API đều đã được nghiệm thu thực tế.

## Đối chiếu PDF báo cáo

Nguồn: `Website-đăng-ký-hoạt-động-tình-nguyện (1).pdf`, 5 trang, đang có ở thư mục Download. Không sửa hoặc ghi đè bản gốc. Đối chiếu với [ma trận CRUD](api/crud-requirements.md), OpenAPI và mã nguồn.

| Yêu cầu trong PDF | Đối chiếu hệ thống |
|---|---|
| CN01 tra cứu và chi tiết | Có API danh sách/filter/chi tiết; run đã đọc chi tiết, chưa nghiệm thu toàn bộ tổ hợp tìm kiếm |
| CN02 tạo tài khoản | Có Auth register; chưa thử gửi email đăng ký trong đợt này |
| CN03 đăng nhập | API login của ba tài khoản demo đều trả 200; Admin vẫn cần MFA cho chức năng quản trị |
| CN04 đăng ký hoạt động | Run đã nộp đơn và chặn trùng trên Supabase thật |
| CN05 kết quả/hủy pending | Có API GET/PATCH/hủy đơn; run hủy đơn sau thu hồi điểm danh. Hệ thống còn cho hủy approved chưa điểm danh theo điều kiện, rộng hơn PDF chỉ pending |
| CN06 tạo/sửa/mở/đóng đăng ký | Có tạo/sửa draft, gửi duyệt và Admin công bố; chưa có endpoint organizer đóng/mở lại đăng ký hoạt động đã công bố. Không thể đánh dấu CN06 hoàn tất hoàn toàn |
| CN07 duyệt/từ chối | Có hai quyết định approve/reject; run mới kiểm tra approve, chưa kiểm tra reject trên Supabase |
| CN08 danh sách được duyệt | Có danh sách ứng viên và lọc trạng thái; chưa kiểm tra riêng kết quả lọc trong run này |

### Nội dung báo cáo cần cập nhật

- Trang 1–3 đang mô tả ba actor gồm Khách, TNV, BTC. Hệ thống thực tế có thêm Admin duyệt tổ chức/hoạt động; cần thêm actor và luồng duyệt, hoặc giải thích đây là chức năng hỗ trợ quản trị ngoài phạm vi trình bày chính.
- Trang 3 mục công nghệ còn là hướng dẫn ví dụ ASP.NET/EF Core/SQL Server. Thay bằng Next.js/React/TypeScript, FastAPI/Python, PostgreSQL trên Supabase, Supabase Auth/Storage và Tailscale Funnel. Backend ba tầng cụ thể là Router → Service → Repository.
- Trang 4–5 dùng INT/NVARCHAR/DATETIME2 và ba bảng TAIKHOAN/HOATDONG/DANGKY. Đây không phải schema đang triển khai. Dùng bảng thực `auth.users`, `profiles`, `organizations`, `activities`, `applications`; ID UUID/text và kiểu PostgreSQL. Mật khẩu băm do Supabase Auth quản lý, không lưu trong profiles.
- Quy tắc mỗi người một đơn: hệ thống giữ lịch sử đơn hủy nhưng có thể nộp lại theo unique index cho đơn đang hiệu lực. Không ghi khóa chính ghép vĩnh viễn như ví dụ SQL Server nếu giữ hành vi hiện tại.
- Tách hủy đơn (giữ lịch sử), xóa draft (có điều kiện), audit append-only và chứng nhận phát sinh từ điểm danh. Không bổ sung CRUD tự do cho audit/chứng nhận chỉ để đủ tên thao tác.
- Chốt CN06 trước khi nộp: cần triển khai API đóng/mở lại có ràng buộc, hoặc sửa phạm vi báo cáo cho khớp chức năng thực tế. Biên bản này không tự nhận phần chưa có là đã đạt.

## Bàn giao tài khoản demo

Theo lựa chọn chủ dự án, dùng ba tài khoản demo hiện có; không tạo tài khoản giảng viên mới. Kiểm tra riêng POST `/api/v1/auth/login` của TNV/BTC/Admin đều trả 200; phiên vừa tạo cho kiểm tra được logout local sau đó. Không đổi mật khẩu hay thu hồi phiên của người khác.

Email/mật khẩu được lưu riêng tại `.secrets/teacher-demo-handoff.md`, bị Git bỏ qua. Không chép vào báo cáo, Postman chia sẻ, ảnh hoặc chat. Admin demo vẫn cần chủ tài khoản hoàn tất MFA; mật khẩu đúng không đủ quyền quản trị. Không bàn giao secret/TOTP seed của Admin QA cho giảng viên.

Giảng viên nhận collection/environment trống trong [docs/api](api/README.md), chạy từng request theo quyền. Mở `start.bat`, lấy URL `/docs` trong bảng một CMD, giữ máy chạy trong lúc kiểm thử. Endpoint demo-login một chạm vẫn không mở qua Funnel; dùng email/mật khẩu để lấy JWT.

## Dữ liệu sau kiểm thử

Các tài khoản, hồ sơ tổ chức, hoạt động và avatar QA được giữ có nhãn để đối soát; audit không bị xóa. Đơn đã hủy, điểm danh đã thu hồi, các phiên trong run thành công đã logout. Manifest riêng ghi ID và thông tin fixture trong `.secrets/accept-*.json`; không công khai mật khẩu/TOTP seed. Cần dọn fixture theo ID chính xác sau nghiệm thu, không xóa theo mẫu tên rộng. Ba tài khoản thử của lần preflight thất bại cũng được ghi riêng, chưa dọn.

Quyền Admin của tài khoản QA run thành công đã được hạ về volunteer sau nghiệm thu. Kết quả Admin 200 trong biên bản là kết quả lúc chạy với quyền đúng và AAL2, không phải quyền còn duy trì sau bàn giao.
