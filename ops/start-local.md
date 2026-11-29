# Khởi động local

Hướng dẫn hiện hành: [docs/05-local-setup.md](../docs/05-local-setup.md).

- `start.bat`: đọc env và chạy hai dịch vụ; thiếu cấu hình thì mở setup.
- `start.bat --check`: kiểm tra trường/dependency, không ghi file hay đăng nhập.
- `start.bat --setup-only`: chọn project, lấy key, nhập DB ẩn, kiểm tra và lưu env.
- `start.bat --setup`: thiết lập rồi chạy web.

Từ đợt rà soát 30/11/2026, tạo project chuyển sang Dashboard để người dùng xem chi phí. Wizard không tự tạo project, chạy bootstrap/schema/seed, bật demo hoặc đổi mật khẩu tài khoản. Cần chuẩn bị runtime role `volunteerhub_api` và schema trên project đã chọn.

Không in secret, stdout/stderr lỗi CLI hoặc lỗi DB thô; không truyền mật khẩu DB qua argv. Env thật bị Git bỏ qua, env mẫu chỉ chứa giá trị mẫu. [Kết quả rà soát](../docs/06-review-2026-11-30.md) ghi rõ các luồng chưa nghiệm thu trên DB thật.
