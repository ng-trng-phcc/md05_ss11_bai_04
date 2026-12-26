# Ghi nhận kế thừa source

- Bài kế thừa: Session 11 Exercise 02 tại `md05_ss11_bai_02`, commit `0e890761a3bdb9a4b7d873a1f5657f78330c1971` (`26-12-26 | md05_ss11_bài_02`). Working tree nguồn sạch tại thời điểm kiểm tra.
- Exercise 02 đã hiện thực reverse proxy path routing; Nginx dùng network namespace chung, frontend `127.0.0.1:3000`, API Gateway `127.0.0.1:8080`, route `/api/` và forwarding headers được giữ lại.
- Frontend: Node.js + Vite build, server fixture Node phục vụ HTML/CSS/JavaScript. Backend: Node.js API Gateway fixture, có health/products và endpoint multipart upload mới tính SHA-256 từ nội dung nhận được.
- Exercise 03 repository được kiểm tra tại commit `38675db280eadf8b78f898cc4d72048429d38ebf`; không kế thừa HTTPS vì không bắt buộc và không cần thêm TLS vào phạm vi bài này.
- Exercise 01 có repository tại `8f46631aee36ec7c104bb2fa52094df14e241aae`; không dùng làm base vì Exercise 02 đã chứa routing cần thiết.
- Không thay source của các workspace trước. Các thay đổi bài 04 được thực hiện trong workspace độc lập. HTML frontend được bổ sung panel giải thích mục tiêu bài; upload endpoint, synthetic fixtures, health/slow verification path và response data phục vụ kiểm chứng.
- Fixture uploads là deterministic binary, không phải ảnh thật; backend lab nhận multipart binary để kiểm tra byte count/hash.
