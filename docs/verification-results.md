# Kết quả xác minh runtime

Ngày: 26-12-2026. Host là openSUSE Tumbleweed/Hyprland; Docker rootless dùng `/run/user/1000/docker.sock`. Lab dùng Compose project `rikkei-ss11-bai04`, cổng loopback `18084`, Nginx `1.30.9-alpine`. Không thay đổi host Nginx, firewall hoặc workload coursework khác.

## Kết quả thật

```text
Small baseline upload: expected=HTTP 200; actual=200; status=PASS
3 MiB baseline upload: expected=HTTP 413; actual=413; status=PASS
Direct backend 3 MiB upload: expected=HTTP 200; actual=200; status=PASS
Baseline Gzip: expected=disabled; actual=no Content-Encoding: gzip; status=PASS
Invalid candidate config: expected=validation fails; actual=exit 1; status=PASS
Graceful reload: expected=successful; actual=2026-12-26T13:58:12.126408+00:00; status=PASS
Nginx container and master identity: expected=unchanged; actual=48807a2b4722be349ff0f84ac60ed44aa8d00e887fb5ee5c4b4221f40d230497 / PID 1 -> 48807a2b4722be349ff0f84ac60ed44aa8d00e887fb5ee5c4b4221f40d230497 / PID 1; status=PASS
Worker replacement: expected=observed; actual=True; status=PASS
Continuous request failures: expected=0; actual=0 (before=0, during/after=0); status=PASS
In-flight request: expected=HTTP 200 + completion marker; actual=200; status=PASS
3 MiB optimized upload and integrity: expected=HTTP 200 + matching SHA-256; actual=200; status=PASS
Near-limit multipart upload: expected=HTTP 200; actual=200; status=PASS
Oversized request: expected=HTTP 413; actual=413; status=PASS
Gzip and identity content integrity: expected=preserved; actual=True; status=PASS

Overall mandatory runtime result: PASS
```

Nginx baseline trả HTTP 413 cho multipart fixture 3 MiB với body request thực tế 3,145,950 bytes. Error log ghi `client intended to send too large body`. Cùng file được gửi trực tiếp tới backend trên `127.0.0.1:8080` và nhận HTTP 200; do đó 413 thuộc policy Nginx 1 MiB, không phải backend. Fixture 512 KiB được nhận trước thay đổi.

Sau `nginx -t` thành công, script gửi `nginx -s reload`. Nginx container ID giữ nguyên; master PID 1 và `/proc` start ticks giữ nguyên. Worker mới xuất hiện (PID cũ 903–914; sau reload có worker mới 1055–1066 cùng worker cũ đang shutdown). Không restart container hoặc frontend/backend.

Trong workload 20 giây, 99 health requests đều thành công, 0 connection errors; 16 hoàn tất trước reload và 83 hoàn tất trong/sau reload. Latency: min 1.558 ms, median 1.86 ms, max 62.462 ms. Một GET delayed 5 giây bắt đầu lúc `2026-12-26T13:58:10.959Z` trước reload lúc `2026-12-26T13:58:12.126408+00:00` và trả HTTP 200 với marker `in-flight-request-completed` sau reload.

Một file 3 MiB và file multipart 9 MiB được nhận sau reload, backend size/SHA-256 trùng fixture. Fixture 11 MiB trả HTTP 413. Đây là request-body boundary; không hàm ý file đúng 10 MiB luôn vừa multipart 10 MiB.

HTML, CSS, JavaScript, JSON thực tế trả `Content-Encoding: gzip`, `Vary: Accept-Encoding`; response `identity` không gzip. Gzip stream hợp lệ và giải nén/identity cho SHA-256 giống baseline. Body reduction: HTML 44.575%, CSS 54.23%, JavaScript 68.612%, JSON 49.104%. Đây là body bytes, không phải tổng network traffic hay page-load improvement.

## Cấu hình lỗi và validation gate

Một candidate riêng thiếu semicolon bị `nginx -t` từ chối với exit 1 và chỉ ra dòng lỗi. Candidate không thay live config và không có reload đi theo. Config tối ưu được test trước reload.

## Giới hạn kết luận

Không thấy gián đoạn trong workload có giới hạn này và request in-flight hoàn tất. Kết quả không chứng minh mọi cấu hình hoặc production reload đều zero downtime. Xem raw JSON/header/process evidence trong thư mục này.
