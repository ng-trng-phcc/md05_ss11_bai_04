# Báo cáo: Gzip HTTP response

## Cấu hình được kiểm tra

```nginx
gzip on;
gzip_vary on;
gzip_min_length 1024;
gzip_comp_level 5;
gzip_proxied any;
gzip_types
    text/plain
    text/css
    application/javascript
    text/javascript
    application/json
    application/xml
    text/xml;
```

HTML không được lặp trong `gzip_types`: Nginx luôn xử lý `text/html` mặc định. Lab đã xác nhận response HTML thật nén được.

- `gzip on`: bật gzip filter.
- `gzip_types`: thêm các MIME textual ngoài HTML mặc định.
- `gzip_min_length 1024`: đặt ngưỡng theo `Content-Length` khi độ dài có sẵn; response chunked không có Content-Length không cung cấp một độ dài đã biết để directive dùng so sánh.
- `gzip_comp_level 5`: mức trung bình; mức 1–9, mức cao hơn có thể giảm bytes thêm nhưng dùng CPU hơn.
- `gzip_vary on`: thêm `Vary: Accept-Encoding` để cache phân biệt representation.
- `gzip_proxied any`: điều khiển nén đối với proxied request theo điều kiện module. Nginx nhận diện proxied request qua `Via`; không nên diễn giải đơn giản thành “mọi request đi qua proxy_pass”.

## Negotiation và kết quả HTTP

Client `Accept-Encoding: gzip` nhận `Content-Encoding: gzip` cho HTML (`text/html`), CSS (`text/css`), JavaScript (`text/javascript`) và JSON (`application/json`). Các response có `Vary: Accept-Encoding`. Client `Accept-Encoding: identity` nhận response không gzip.

Body compressed được lưu tạm ngoài Git, `gzip` decode thành công và SHA-256 khớp từng byte với response baseline chưa nén. Identity body cũng khớp baseline. Chi tiết header/hash ở [`optimized-response-headers.txt`](evidence/optimized-response-headers.txt), [`gzip-integrity-verification.json`](evidence/gzip-integrity-verification.json).

## Số đo thật

| Resource | MIME | Gốc (bytes) | Gzip (bytes) | Giảm body (%) |
|---|---|---:|---:|---:|
| HTML | text/html; charset=utf-8 | 1189 | 659 | 44.575 |
| CSS | text/css; charset=utf-8 | 1442 | 660 | 54.23 |
| JavaScript | text/javascript; charset=utf-8 | 227100 | 71282 | 68.612 |
| JSON | application/json; charset=utf-8 | 1395 | 710 | 49.104 |

Số đo là HTTP response body representation; không gồm header overhead hay toàn bộ traffic. Không đo production CPU, browser render, RTT hay page-load time; phần trăm body reduction không phải phần trăm tăng tốc trang. Kết quả phụ thuộc nội dung. PNG/JPEG/ZIP thường đã nén và không phù hợp để gzip thêm.

Gzip có CPU cost. Với HTTPS, tránh nén tùy tiện response chứa secret lẫn dữ liệu attacker-controlled vì compression side-channel có thể làm lộ thông tin trong một số trường hợp.
