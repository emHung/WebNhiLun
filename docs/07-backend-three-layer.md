# Backend ba lớp — triển khai ngày 01/12/2026

Yêu cầu đối chiếu từ ảnh của giảng viên: backend nhận HTTP, trả JSON cho các chức năng trong báo cáo, có thao tác thêm/sửa/xóa phù hợp, dùng mô hình ba lớp hoặc nhiều lớp và cung cấp đường dẫn kiểm thử từ xa.

## Cấu trúc triển khai

1. `app/routers/`: giữ URL, schema đầu vào, dependency JWT/vai trò/MFA, HTTP status và chuyển lời gọi sang service.
2. `app/services/*_service.py`: xử lý nghiệp vụ, kiểm tra quyền sở hữu/trạng thái, transaction, thông báo/audit và gọi repository.
3. `app/repositories/`: chứa truy vấn SQL và thao tác dữ liệu. Service truyền đúng connection đang nằm trong transaction, không tự mở connection mới cho từng truy vấn.

`app/api.py` giữ vai trò ghép router và tương thích import; không còn là nơi chứa toàn bộ nghiệp vụ và SQL. Các service hỗ trợ Storage/PDF/Auth upstream vẫn là tích hợp ngoài. `core` tiếp tục chịu trách nhiệm JWT, phiên, cấu hình và giới hạn tần suất.

## Tương thích và phạm vi

- Giữ nguyên route, payload, dependency và response hiện có; so sánh OpenAPI trước/sau khi tách lớp.
- Tách cả các handler full-mode đang giữ trong mã, không chỉ màn hình simple.
- Bổ sung sửa hồ sơ tổ chức, sửa đơn pending, xóa draft không có phụ thuộc; không hard-delete hoạt động đã có lịch sử.
- Sửa draft bị từ chối cho phép gửi duyệt lại theo quyền owner và trạng thái tổ chức.
- Audit là append-only; chứng nhận phát sinh và thu hồi theo điểm danh. Không tạo CRUD tự do cho các bản ghi này chỉ để đủ tên thao tác.
- Không thay Auth/database thật, không seed hoặc migration production trong quá trình tách mã.

## Kiểm chứng đã thực hiện

- Kiểm thử cấu trúc ba lớp và dependency hướng xuống, contract OpenAPI không đổi với endpoint cũ.
- Kiểm thử service/repository và lỗi quyền/trạng thái cho các endpoint thêm.
- Chạy lại toàn bộ kiểm thử offline và build frontend.
- Tạo collection Postman/OpenAPI không chứa token hoặc mật khẩu.
- Tunnel chỉ được bật sau kiểm tra readiness, giữ auth và giới hạn dữ liệu; tách việc chuẩn bị công cụ khỏi việc xác nhận URL thật và DB thật hoạt động.

Ghi nhận mới nhất ngày 01/12/2026: 112 kiểm thử backend được phát hiện, 110 đạt và 2 integration test Docker opt-in bỏ qua trong lần chạy thường. Hai integration test PostgreSQL đã đạt trong đợt chạy riêng trước đó. Build frontend và Bandit đạt ngưỡng hiện hành; 4 kiểm thử logic MFA đạt. Không chạy lại Docker trong đợt kiểm thử Supabase thật.

Đã chạy 34/34 ca luồng lõi với Auth/JWT/PostgreSQL/Storage Supabase thật qua FastAPI ASGI, không override dependency. Kiểm tra 23 route HTTP anonymous và HTTPS Funnel cũng đạt theo chế độ simple. Phạm vi và nhánh chưa nghiệm thu: [biên bản Supabase](11-supabase-acceptance-2026-12-01.md), [rà soát hệ thống](12-system-review-and-tailscale-login.md) và [MFA](13-admin-mfa-flow.md). [Báo cáo 10](10-teacher-backend-review-2026-12-01.md) là ghi nhận lịch sử của giai đoạn tách lớp.

Các handler trả JSON theo contract cũ. Endpoint tải CSV/PDF cố ý trả tệp; login/register giữ JSON thô của provider để tương thích SDK. Logout mới trả envelope `success/data`, thu hồi phiên local qua Supabase; không được mô tả thành xóa tài khoản.

Không bổ sung sửa/xóa audit hoặc CRUD chứng nhận tùy ý. Chưa có đóng/xóa tài khoản và chưa mở CRUD đầy đủ các module full không nằm trong báo cáo lõi; [ma trận CRUD](api/crud-requirements.md) ghi rõ để không nhận nhầm phạm vi với thầy.
