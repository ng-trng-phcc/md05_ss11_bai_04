# Rikkei DevOps — Module 05 / Session 11 / Exercise 04

## Nginx optimization: upload limits, Gzip, graceful reload

Bài lab tái hiện HTTP 413 do Nginx request-body limit 1 MiB, đổi sang `client_max_body_size 10m`, bật Gzip cho nội dung text, xác thực config trước graceful reload và đo service continuity trên stack cô lập.

### Kết quả chính

- Baseline multipart upload 3 MiB: HTTP 413; gửi cùng file thẳng tới backend: HTTP 200.
- Sau reload: 3 MiB và 9 MiB upload thành công, size/hash do backend tính trùng fixture; 11 MiB bị HTTP 413.
- HTML/CSS/JavaScript/JSON được gzip khi client gửi `Accept-Encoding: gzip`; identity client nhận dữ liệu không gzip. Nội dung giải nén giống baseline từng byte.
- 20 giây health workload: 99 request thành công, 0 connection error; master PID và container không đổi, worker mới được tạo; request 5 giây đang chạy qua reload hoàn tất HTTP 200.
- `nginx -t` từ chối candidate sai cú pháp; không reload candidate đó.

| Resource | Gốc | Gzip | Giảm body |
|---|---:|---:|---:|
| HTML | 1189 B | 659 B | 44.575% |
| CSS | 1442 B | 660 B | 54.23% |
| JavaScript | 227100 B | 71282 B | 68.612% |
| JSON | 1395 B | 710 B | 49.104% |

Đây là số byte body, không phải tổng network traffic hay cam kết cải thiện thời gian tải tương ứng.


## Ảnh chụp xác thực

Các ảnh dưới đây được chụp bằng `grim` từ xterm thật trên workspace Hyprland cô lập; mỗi ảnh qua OCR assertion và SHA-256. Không ảnh nào được dựng hoặc chỉnh sửa nội dung.

### A. Baseline, hạ tầng và lỗi 413

![Nginx baseline 1 MiB, Gzip off](homework/session_11/exercise_04/01_original_nginx_upload_limit.png)
![Nginx, frontend và backend đang chạy](homework/session_11/exercise_04/02_nginx_frontend_backend_running.png)
![Upload 3 MiB trả HTTP 413](homework/session_11/exercise_04/03_http_413_upload_failure.png)
![Nginx ghi log body quá lớn](homework/session_11/exercise_04/04_nginx_request_body_error_log.png)

### B. Cấu hình, validation và reload

![Giới hạn 10 MiB](homework/session_11/exercise_04/05_client_max_body_size_10m.png)
![Cấu hình Gzip](homework/session_11/exercise_04/06_nginx_gzip_configuration.png)
![nginx -t thành công](homework/session_11/exercise_04/07_nginx_configuration_test_success.png)
![Graceful reload](homework/session_11/exercise_04/08_nginx_graceful_reload.png)
![Master giữ nguyên, worker thay mới](homework/session_11/exercise_04/09_nginx_master_process_unchanged.png)
![Request continuity và in-flight response](homework/session_11/exercise_04/10_zero_downtime_reload_verification.png)

### C. Upload, response Gzip và kết quả

![3 MiB upload thành công sau reload](homework/session_11/exercise_04/11_avatar_upload_success_after_reload.png)
![Near-limit thành công và body quá 10 MiB bị từ chối](homework/session_11/exercise_04/12_ten_megabyte_limit_verified.png)
![Gzip HTTP response headers](homework/session_11/exercise_04/13_gzip_response_headers.png)
![So sánh byte body thật](homework/session_11/exercise_04/14_gzip_compression_comparison.png)
![Tóm tắt xác minh tự động](homework/session_11/exercise_04/15_nginx_optimization_verification_passed.png)

## Chạy lại

```bash
cp .env.example .env
DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock docker compose -p rikkei-ss11-bai04 up -d --build
./scripts/verify-nginx-optimization.sh
```

Chỉ Nginx publish `127.0.0.1:18084`. Fixture bytes được tạo tự động và không commit.

## Tài liệu

- [Kết quả runtime và giới hạn đo](docs/verification-results.md)
- [Runbook và lệnh Ubuntu tham khảo](docs/runbook.md)
- [Nghiên cứu tài liệu chính thức](docs/research-notes.md)
- [Source kế thừa](docs/source-inheritance.md)
- [Evidence JSON và HTTP headers](docs/evidence/)
- [Cấu hình tối ưu lab](nginx/default.conf)
- [Cấu hình native Ubuntu tham khảo](nginx/sites-available/default)
- [Baseline lỗi 1 MiB](docs/legacy/default.conf)

## Production command

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Lệnh chỉ chạy trên host Ubuntu production sau khi kiểm tra unit/config/upstream. Không chạy native systemd trên openSUSE lab. `systemctl restart nginx` là stop/start và có thể gây gap tùy unit; `systemctl daemon-reload` chỉ nạp lại systemd unit definitions. Reload thường thay worker graceful trong khi master còn nguyên, nhưng kết quả lab hữu hạn không bảo đảm mọi production reload không gián đoạn.

## Source

Tái sử dụng frontend, API Gateway và reverse-proxy topology đã xác minh ở Exercise 02 commit `0e890761a3bdb9a4b7d873a1f5657f78330c1971`. Exercise 03 HTTPS không đưa vào vì không bắt buộc.
