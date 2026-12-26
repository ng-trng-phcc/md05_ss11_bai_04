# Báo cáo: validate và graceful reload

## Master và worker

Nginx master đọc/đánh giá cấu hình và quản lý worker; worker xử lý request. Lab ghi trước/sau từ container `/proc` và Docker inspect: container ID giữ nguyên, master PID 1 và start ticks `791508` giữ nguyên. Worker trước là PID 903–914. Sau reload worker PID 1055–1066 mới xuất hiện; một worker cũ còn ở trạng thái `is shutting down` lúc snapshot, phù hợp với graceful drain.

## Safe deploy

Trước áp dụng cấu hình mới, chạy:

```bash
docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -t
```

Output thật xác nhận syntax OK và test successful. Sau đó chạy:

```bash
docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -s reload
```

Đây là reload signal của Nginx, không restart/recreate container. New workers load cấu hình; workers cũ ngừng nhận việc mới và thoát sau khi xử lý connection đang mở. Sau reload, upload 3 MiB/9 MiB và Gzip đều được xác minh qua HTTP để chứng minh config mới thực sự active.

Một candidate config riêng bị thiếu semicolon trả `nginx -t` exit 1 với lỗi chỉ rõ dòng. Candidate không ghi vào live file; reload không chạy sau test fail. Cấu hình canonical luôn được phục hồi về optimized.

## Continuity measurement

Trong workload có giới hạn khoảng 20 giây, 99 request health thành công, 0 failure/connection error; 16 request hoàn thành trước thời điểm reload và 83 trong/sau. Latency min 1.558 ms, median 1.86 ms, max 62.462 ms. Request delayed 5 giây được backend nhận trước reload, bắt đầu lúc `2026-12-26T13:58:10.959Z`, reload lúc `2026-12-26T13:58:12.126408+00:00`, hoàn tất sau đó với HTTP 200 và marker `in-flight-request-completed`.

Kết luận chính xác: không quan sát thấy gián đoạn trong cửa sổ thử nghiệm có giới hạn này và request đang chạy được hoàn tất. Không phải cam kết rằng mọi reload hay loại connection dài hạn đều luôn không downtime.

## Ubuntu systemd: tham khảo, không chạy trên workstation

Lệnh production khuyến nghị:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

`nginx -t` kiểm tra syntax và cố mở tài nguyên được tham chiếu; không chứng minh upstream/application. Với systemd unit Nginx thông thường, `systemctl reload nginx` yêu cầu service reload cấu hình. Master Nginx thường còn nguyên, worker mới nhận config và worker cũ drain graceful.

`systemctl restart nginx` là stop rồi start service; tùy `ExecStop`, timeout, socket handling và kiến trúc, có thể thay master/listener, reset connection hoặc gây availability gap. Không khẳng định mọi restart chắc chắn ngắt mọi request, nhưng restart không phải lựa chọn mặc định cho thay đổi config reloadable.

`systemctl daemon-reload` nạp lại systemd unit definitions, không reload `nginx.conf` trong Nginx.

Reload không phải guarantee tuyệt đối: lỗi tài nguyên/cấu hình, listener changes, thiếu tài nguyên lúc overlap workers, upstream failure, timeout và long-lived connection có thể ảnh hưởng. Nếu Nginx không áp dụng config mới, thường tiếp tục config cũ và log lỗi. Production cần version-control/backup, syntax test, reload, error-log inspection, smoke test, health monitoring và rollback đã diễn tập.
