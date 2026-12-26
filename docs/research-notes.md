# Ghi chú nghiên cứu chính thức

Ngày kiểm chứng: 26-12-2026. Đây là ghi chú cho lab Nginx cô lập trên openSUSE Tumbleweed; hướng dẫn systemd/UFW trong phần triển khai VPS là tài liệu tham khảo Ubuntu, không chạy trên máy trạm.

## Nguồn chính thức và kết luận

- [HTTP core module](https://nginx.org/en/docs/http/ngx_http_core_module.html): `client_max_body_size` đặt giới hạn kích thước toàn bộ request body ở `http`, `server` hoặc `location`; mặc định là `1m`. Khi vượt giới hạn, Nginx trả 413. `0` tắt kiểm tra, vì vậy lab không dùng giá trị đó.
- [Gzip module](https://nginx.org/en/docs/http/ngx_http_gzip_module.html): `gzip` bật bộ lọc; `gzip_types` thêm MIME type ngoài `text/html` vốn đã được xử lý mặc định. `gzip_min_length` chỉ xét phản hồi có `Content-Length`; nếu upstream phản hồi chunked không có độ dài biết trước, điều kiện ngưỡng không thể được đánh giá theo cách đó. `gzip_comp_level` có khoảng 1–9; mức cao hơn tốn CPU. `gzip_vary` thêm `Vary: Accept-Encoding`. `gzip_proxied` xét request được nhận diện là proxied theo header `Via` và các tham số của directive; nó không đơn giản có nghĩa “mọi response từ proxy_pass”.
- [Reverse proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html): `proxy_pass` chuyển request tới upstream; cấu hình giữ các header `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto` của bài 02.
- [Command-line parameters](https://nginx.org/en/docs/switches.html): `nginx -t` kiểm tra cú pháp và cố mở các file được tham chiếu; nó không chứng minh ứng dụng/upstream hoạt động.
- [Controlling Nginx](https://nginx.org/en/docs/control.html) và [NGINX runtime control](https://docs.nginx.com/nginx/admin-guide/basic-functionality/runtime-control/): reload gửi HUP tới master. Master kiểm tra và áp dụng cấu hình, mở worker mới; worker cũ ngừng nhận kết nối mới và đóng sau khi xử lý việc đang làm. Nếu cấu hình mới không áp dụng được, master giữ cấu hình cũ và ghi lỗi. Reload giảm gián đoạn nhưng không phải cam kết tuyệt đối cho mọi request/connection.
- [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/): service có thể dùng DNS/tên service trong network. Bài này kế thừa kiến trúc network namespace dùng chung của bài 02, với frontend, backend và Nginx truy cập loopback trong namespace của Nginx; chỉ Nginx publish cổng loopback trên host.
- [Ubuntu systemd service management](https://documentation.ubuntu.com/server/how-to/networking/install-nginx/): thao tác unit systemd như `reload`, `restart` phụ thuộc định nghĩa unit. `systemctl daemon-reload` nạp lại định nghĩa unit của systemd, không nạp cấu hình ứng dụng Nginx.
- [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html): `ExecReload=` của unit có thể khác nhau; lệnh bắn signal bất đồng bộ không nhất thiết chờ daemon hoàn tất. Kiểm tra unit của VPS trước khi dựa vào hành vi cụ thể.

## Kích thước upload

`client_max_body_size 10m` giới hạn **request body**, không phải riêng phần file. Multipart có boundary, header và CRLF overhead. Fixture 9 MiB được chọn an toàn dưới ngưỡng; file đúng 10 MiB có thể làm tổng multipart request vượt 10 MiB. Nếu yêu cầu sản phẩm là file đủ đúng 10 MiB, cần request limit cao hơn một chút và kiểm tra file size riêng trong ứng dụng.

## Content negotiation và Gzip

Client gửi `Accept-Encoding: gzip`; phản hồi được nén có `Content-Encoding: gzip`. Với `Accept-Encoding: identity`, phản hồi giữ representation gốc. `Vary: Accept-Encoding` giúp cache phân biệt hai representation. Không nên nén ảnh PNG/JPEG/ZIP đã nén. Gzip chỉ nén body; số đo trong lab không tính header, latency, render time hay CPU production. Không bật tùy tiện cho response HTTPS chứa secret đồng thời có dữ liệu do attacker điều khiển vì rủi ro side-channel kiểu compression oracle.

## Reload và restart

Chuỗi native VPS khuyến nghị:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

`&&` chỉ chạy reload khi test trả exit code 0. `systemctl reload nginx` yêu cầu unit thực hiện reload; Nginx thường giữ master, mở worker mới và drain worker cũ. `systemctl restart nginx` là stop rồi start theo unit, có thể thay master/listener và làm rớt request tùy `ExecStop`, timeout và kiến trúc; không phải mọi restart đều chắc chắn cắt mọi kết nối. `systemctl daemon-reload` chỉ nạp lại unit definitions.

Thứ tự vận hành: version-control/backup config, `nginx -t`, graceful reload, xem error log, smoke test application, theo dõi health và giữ rollback procedure. Lab chỉ chứng minh cửa sổ đo cụ thể, không chứng minh mọi production reload tuyệt đối không downtime.
