# Hướng dẫn triển khai và vận hành

## Lab cô lập trên openSUSE workstation

```bash
cp .env.example .env
DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock docker compose -p rikkei-ss11-bai04 config -q
DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock docker compose -p rikkei-ss11-bai04 up -d --build
./scripts/verify-nginx-optimization.sh
```

Endpoint chỉ bind `127.0.0.1:18084`. Frontend và backend không publish port. Compose project là `rikkei-ss11-bai04`; Nginx là `rikkei-ss11-bai04-nginx`.

## Cấu hình Nginx

Cấu hình đang chạy trong lab: [`nginx/default.conf`](../nginx/default.conf). Bản cũ có giới hạn 1 MiB và gzip off được lưu tại [`docs/legacy/default.conf`](legacy/default.conf). Bản tham khảo native Ubuntu nằm ở [`nginx/sites-available/default`](../nginx/sites-available/default).

`client_max_body_size` có thể đặt trong `http`, `server` hoặc `location`; cấu hình coursework đặt ở `server` để giới hạn virtual host. Với production, có thể đặt riêng trong location upload để không mở rộng giới hạn ở mọi endpoint.

`gzip on` bật filter. `gzip_types` thêm CSS, JavaScript, JSON, XML và plain text; HTML được Nginx xử lý mặc định. `gzip_min_length 1024` tránh nén response nhỏ khi có Content-Length biết trước; response upstream chunked có thể không cung cấp độ dài để directive so sánh. `gzip_comp_level 5` là mức vừa phải, cân bằng CPU và kích thước. `gzip_vary on` tạo `Vary: Accept-Encoding`. `gzip_proxied any` cho phép xử lý response theo nhóm request proxied; Nginx đánh giá `Via` và các tham số theo tài liệu module.

## VPS Ubuntu: tham khảo, chưa chạy trên workstation

Sau khi cài Nginx và đặt file site tại `/etc/nginx/sites-available/default`, kiểm tra symlink trong `sites-enabled` và xác nhận upstream thực tế. Không ghi đè `/etc/nginx` trên máy openSUSE bằng nội dung tham khảo này.

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Kiểm tra sau reload:

```bash
sudo systemctl status nginx --no-pager
sudo journalctl -u nginx --since '5 minutes ago' --no-pager
curl -i -H 'Accept-Encoding: gzip' https://your-host.example/health
```

Nếu cấu hình test fail, nhờ `&&` mà reload không chạy. Nếu reload thành công nhưng smoke test thất bại, khôi phục config đã version-control, chạy `sudo nginx -t`, reload lại và xác nhận upstream/health. Reload khác restart: reload giữ master thông thường và thay worker graceful; restart chạy chu trình stop/start có thể gây availability gap. `systemctl daemon-reload` chỉ đọc lại systemd unit definitions.

## Upload boundary và vận hành an toàn

10 MiB là giới hạn request body toàn phần. Multipart file 9 MiB thực tế đã qua; request body vượt 10 MiB trả 413. Không đặt `client_max_body_size 0`. Ứng dụng vẫn phải kiểm tra kích thước file, MIME/content thực tế, authentication, rate, timeout, quota, temp storage, malware scan phù hợp và theo dõi 413. Lab dùng synthetic bytes, không lưu upload lâu dài.

Gzip không nên bật không xét ngữ cảnh cho response HTTPS có secrets cùng attacker-controlled content. Theo dõi CPU, bandwidth, cache behavior, request failures và upstream health ở production.
