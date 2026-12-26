# Báo cáo: giới hạn upload và HTTP 413

## Nguyên nhân

Baseline tái hiện có `client_max_body_size 1m;`. Nginx core module đặt giới hạn cho toàn bộ request body; kích thước vượt giới hạn bị từ chối bằng HTTP 413 trước khi upstream xử lý. Đây là baseline phòng lab có chủ đích, không khẳng định là cấu hình thật của một server production cụ thể.

## Kết quả baseline

- Synthetic fixture nhỏ: 524,288 bytes, SHA-256 `33bc8aab40703678c3ebe94d2dd8f2afff285dd901f9234e841e4679f8204fd5`; upload qua Nginx thành công và backend trả đúng size/hash.
- Fixture 3 MiB: 3,145,728 file bytes. Multipart request body thực tế mà Nginx log là **3,145,950 bytes**.
- Qua Nginx baseline: HTTP 413, body là lỗi Nginx.
- Nginx error log thật: `client intended to send too large body: 3145950 bytes`.
- Cùng fixture gửi trực tiếp trong network namespace tới `127.0.0.1:8080/api/avatar`: HTTP 200; backend đọc file, trả 3,145,728 bytes và SHA-256 `f6dd7fec8584ad00219a447071c1fa368a1caee4d9c146083d233713ddccd2c0`. Điều này phân biệt limit proxy với limit backend.

Raw evidence: [`baseline-upload-response.txt`](evidence/baseline-upload-response.txt), [`nginx-upload-error.log`](evidence/nginx-upload-error.log), [`upload-verification.json`](evidence/upload-verification.json).

## Cấu hình sửa

```nginx
client_max_body_size 10m;
```

Nginx giới hạn **toàn request body**, không riêng file. Multipart có boundary, per-part headers, CRLF và metadata. Vì thế file đúng 10 MiB có thể tạo body lớn hơn 10 MiB. Để yêu cầu file có thể đủ đúng 10 MiB, production có thể cần body limit nhỉnh hơn và application-level validation giữ file-size policy. Bài lab dùng file multipart 9 MiB làm near-limit acceptance, không tuyên bố mọi file 10 MiB đều được chấp nhận.

## Kết quả sau graceful reload

- File 3 MiB: HTTP 200; backend nhận đủ bytes và SHA-256 đúng.
- File 9 MiB: HTTP 200; backend nhận đủ bytes và SHA-256 đúng.
- File 11 MiB: HTTP 413; giới hạn trên vẫn có hiệu lực.
- Upload nhỏ baseline vẫn thành công.

Fixtures là deterministic binary synthetic files, không phải ảnh; chúng không chứa dữ liệu người dùng và không được commit. Fixture generator tái tạo kích thước và hash trong `scripts/generate-upload-fixtures.py`.

## Vận hành an toàn

Body limit lớn hơn tăng chi phí buffer/temp-file, băng thông và khả năng chiếm tài nguyên. Production nên phối hợp file size validation, kiểm tra MIME và nội dung thật, auth, rate limiting, timeout, dọn temp storage, quota, malware scanning phù hợp và giám sát 413. Không đặt `client_max_body_size 0` nếu cần enforcement.
