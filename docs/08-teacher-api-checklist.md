# Checklist bàn giao kiểm thử API

Checklist dùng cho giảng viên kiểm thử lại trên môi trường được cấp và dữ liệu thử riêng. Bộ bàn giao công khai không có credential, không tự seed, không mở DB/network khi xuất schema. Đã có [34 ca luồng lõi trên Supabase thật](11-supabase-acceptance-2026-12-01.md); các ô dưới đây vẫn để trống vì chưa phải biên bản thao tác của giảng viên, và run 34 ca chưa bao phủ mọi bước trong checklist.

## Phần còn phải chốt trước khi nộp

- [ ] Kiểm tra lại và hoàn thiện các nhánh còn thiếu trên project Supabase thử nghiệm thật theo [phạm vi run 34 ca](11-supabase-acceptance-2026-12-01.md). Ghi kết quả từng bước, không dùng kết quả mock/DB Docker cũ để thay cho Supabase Auth/Storage thật hoặc luồng trình duyệt.
- [ ] Báo cáo chỉ ghi đúng chức năng đang nộp ở simple/full. Đối chiếu [ma trận CRUD](api/crud-requirements.md): chưa có đóng/xóa tài khoản, sửa Stories và một số CRUD module full. Nếu những chức năng này có trong báo cáo nộp, cần hoàn thiện trước khi ghi đạt. Audit và chứng nhận dẫn xuất phải giải thích ràng buộc nghiệp vụ, không tự thêm sửa/xóa tùy ý.
- [ ] Gửi kèm collection/environment trống, sơ đồ Router → Service → Repository → DB, bảng endpoint và biên bản request/response đã che dữ liệu nhạy cảm. CSV/PDF là endpoint tải tệp, không mô tả chúng là JSON.
- [ ] Dùng `start.bat` mở bảng một CMD, thử URL Funnel từ một thiết bị ngoài tailnet và kiểm tra tài khoản của giảng viên. Giữ máy chạy đúng buổi thầy kiểm tra. Không cần Docker để thầy gọi API; bộ kiểm thử DB riêng bằng Docker là tùy chọn và chưa được chuyển sang chạy remote.

## Chuẩn bị

- [ ] Xuất lại bằng hướng dẫn `api/README.md` sau khi các route refactor ổn định; ghi ngày, revision local và số operation trong inventory vào biên bản.
- [ ] Import collection v2.1 và environment; xác nhận mọi giá trị ban đầu rỗng.
- [ ] Dùng Postman hỗ trợ skipRequest; kiểm tra request ghi khi `allowRequest` rỗng bị skip, không gửi. Không dùng runner cả collection.
- [ ] Nhận URL staging và tài khoản theo vai trò qua kênh riêng; tự điền token vào private environment. Không dùng production hay dữ liệu người thật.
- [ ] Chốt simple/full mode, tài khoản admin có yêu cầu MFA và ownership dữ liệu thử. Chọn file upload an toàn, không chứa thông tin cá nhân.

## Thứ tự thao tác

1. GET health rồi health/ready; phân biệt liveness và readiness có phụ thuộc DB. GET metrics, filters, hoạt động công khai. Ghi status/body thực tế, không coi lỗi DB là xuất schema thất bại.
2. Login từng tài khoản qua raw provider JSON; kiểm tra register/recover riêng chỉ khi được phép gửi email thử. Điền PKCE/CAPTCHA thật được cấp. Không lưu response token vào biên bản. Kiểm tra auth/me với đúng token.
3. Volunteer GET/PATCH profile, kiểm tra thay đổi qua GET lại. Thử input sai, field lạ và trường bị cấm null theo schema (422), thiếu token (401), sai vai trò (403 tùy route). Profile deactivate chưa được triển khai, không tạo request giả.
4. Với tài khoản thử riêng: POST hồ sơ tổ chức pending; GET lại. PATCH ít nhất một trường, xác nhận gửi lại pending. Kiểm thử rejected rồi sửa gửi lại bằng admin/tài khoản đúng quyền. Với một hồ sơ pending/rejected chưa có hoạt động, DELETE rút hồ sơ, GET xác nhận và kiểm tra vai trò volunteer. Chuẩn bị hồ sơ khác cho luồng tiếp theo; việc tạo dữ liệu chỉ qua Send được phép, không seed script.
5. Admin duyệt tổ chức. Organizer tạo hoạt động tương lai; dùng publish=false cho draft. GET/PUT và upload banner nếu cần. DELETE một draft/rejected chưa có lịch sử riêng, GET xác nhận không còn. Giữ hoạt động khác để admin duyệt và mở đăng ký. Không cố xóa tài nguyên thật để chứng minh CRUD.
6. Volunteer apply (201), GET đơn, PATCH shift/experience/skills khi pending rồi GET xác nhận. Dùng hai đơn/dữ liệu thử khác nhau để kiểm tra DELETE alias cancellation và POST cancel: JSON 200 có status cancelled, bản ghi/lịch sử được giữ. Lặp hủy theo trạng thái phải trả lỗi nghiệp vụ, không giả định idempotent 204.
7. Với đơn riêng còn hiệu lực: organizer xem applicants, review, tải CSV rồi check-in. Volunteer xem certificates; verify code công khai và tải PDF với token có quyền. Mở CSV/PDF thật để kiểm tra nội dung, dấu tiếng Việt, quyền sở hữu, không chỉ HTTP 200.
8. GET thông báo, đánh dấu đọc, đọc tất cả; xác nhận lại qua GET. Admin đọc audit và tải CSV; xác nhận log tương ứng với thao tác vừa làm. Không sửa/xóa audit trực tiếp.
9. Nếu có full mode được cấp: thực hiện từng operation stories/themes/favorites/documents theo tag và inventory, kiểm tra trạng thái sau mỗi write. Trong simple mode ghi rõ route deferred trả 404 có chủ đích, không đánh dấu success test xanh giả.

Mỗi bước ghi: method/path, vai trò, dữ liệu thử đã che, expected/actual status, thay đổi quan sát được, pass/fail và request ID nếu có. Đặt allowRequest đúng tên request ngay trước mỗi write và xóa ngay sau. Không export environment chứa secret; che token/email/thông tin cá nhân ở ảnh và log.

## Biên và quyền cần kiểm tra riêng

- [ ] PATCH organization rỗng/field lạ/null tên: 422; hồ sơ approved không được sửa hoặc xóa (409); chưa có hồ sơ 404. Pending/rejected có hoạt động không được xóa (409).
- [ ] DELETE activity sai chủ sở hữu: không truy cập được; draft/rejected có lịch sử hoặc trạng thái không được phép: 409. Kiểm tra không mất dữ liệu và không có ghi chéo tài khoản.
- [ ] PATCH application rỗng/shift rỗng: 422; đơn approved/checked-in/historical hoặc hết hạn/đóng đăng ký bị chặn. Kiểm tra status cụ thể từ service hiện tại; trạng thái không cho sửa trả 409, không tự gán tất cả lỗi về 422.
- [ ] Hủy đơn checked-in/historical hoặc rejected/cancelled bị chặn 409; ID không thuộc mình không được làm thay đổi dữ liệu. Không mong DELETE hủy đơn trả 204.
- [ ] Thử ID không tồn tại, token thiếu/hết hạn, sai vai trò, sai owner, apply trùng, hết chỗ/hết hạn, upload loại/kích thước không hợp lệ. Ghi expected status theo hợp đồng/service hiện tại; không chấp nhận 5xx là lỗi input hợp lệ.
- [ ] CSV đúng Content-Type text/csv, PDF application/pdf, có bytes và quyền đúng. Signed URL hết hạn không được coi là liên kết vĩnh viễn.
- [ ] Đối chiếu các khoảng trống CRUD trong `api/crud-requirements.md`; không đánh dấu account deletion, chỉnh audit hoặc CRUD chứng nhận là đã triển khai.

## Kết thúc

- [ ] Thu hồi/xóa dữ liệu thử bằng nghiệp vụ được phép; dữ liệu đã có lịch sử cần quy trình quản trị, không xóa DB trực tiếp.
- [ ] Xóa allowRequest, captureLoginAs và token khỏi bản định chia sẻ; không chia sẻ run report chứa response đăng nhập.
- [ ] Ghi các lỗi/blocker staging riêng với kết quả kiểm thử exporter offline. Việc xuất đủ route không chứng minh auth/DB/storage/SMTP thực tế hoạt động.
