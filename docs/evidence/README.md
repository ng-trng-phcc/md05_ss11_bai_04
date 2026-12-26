# Evidence index

These are outputs from the latest full verifier run on 2026-12-26. The verifier writes sanitized response/status data and does not store upload bodies here.

- `verification-summary.txt`: assertion outcomes.
- `baseline-upload-response.txt`, `direct-backend-upload-response.txt`, `nginx-upload-error.log`: real baseline 413 and backend bypass result.
- `baseline-response-headers.txt`, `optimized-response-headers.txt`: actual HTTP headers for HTML/CSS/JS/JSON.
- `upload-verification.json`: fixture and backend received sizes/SHA-256.
- `gzip-performance-comparison.json`, `gzip-integrity-verification.json`: transferred body bytes, ratios, MIME/header/identity/decompressed checks.
- `nginx-process-before.json`, `nginx-process-after.json`: container/master/worker identity and Linux process start ticks.
- `reload-request-continuity.json`, `in-flight-request-verification.json`: timestamped repeated requests and delayed request spanning reload.
- `screenshot-raw/`: screenshots captured from actual terminal output on the Hyprland desktop.
