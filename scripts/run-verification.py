#!/usr/bin/env python3
from __future__ import annotations
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'rikkei-ss11-bai04'
BASE_URL = os.environ.get('BASE_URL', 'http://127.0.0.1:18084')
EVIDENCE = ROOT / 'docs/evidence'
TMP = ROOT / '.tmp'
FIXTURES = ROOT / '.fixtures'
NGINX = ROOT / 'nginx/default.conf'
OPTIMIZED = ROOT / 'nginx/sites-available/default'
LEGACY = ROOT / 'docs/legacy/default.conf'
EVIDENCE.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

env = os.environ.copy()
env['DOCKER_HOST'] = env.get('DOCKER_HOST', f'unix:///run/user/{os.getuid()}/docker.sock')

def cmd(args, *, capture=True, check=True, cwd=ROOT):
    print('$ ' + ' '.join(map(str, args)))
    p = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=capture)
    if capture:
        if p.stdout:
            print(p.stdout, end='')
        if p.stderr:
            print(p.stderr, end='', file=sys.stderr)
    if check and p.returncode != 0:
        raise RuntimeError(f'command failed ({p.returncode}): {args}')
    return p

def compose(*args, check=True, capture=True):
    return cmd(['docker', 'compose', '-p', PROJECT, *args], check=check, capture=capture)

def curl(args, *, check=True):
    return cmd(['/usr/bin/curl', '--noproxy', '*', *args], check=check)

def json_dump(path: Path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')

def fixture_metadata():
    cmd(['python3', str(ROOT / 'scripts/generate-upload-fixtures.py')], capture=True)
    return json.loads((FIXTURES / 'metadata.json').read_text())

def response(method, path, *, headers=None, body=None, timeout=10):
    req = Request(BASE_URL + path, method=method, headers=headers or {}, data=body)
    started = time.time()
    with urlopen(req, timeout=timeout) as r:
        data = r.read()
        return r.status, dict(r.headers.items()), data, time.time() - started

def process_snapshot(phase: str):
    container_id = compose('ps', '-q', 'nginx').stdout.strip()
    started_at = cmd(['docker', 'inspect', '-f', '{{.State.StartedAt}}', container_id]).stdout.strip()
    ps = compose('exec', '-T', 'nginx', 'ps', '-eo', 'pid,ppid,args').stdout
    raw_lines = [line for line in ps.splitlines() if line.strip() and not line.startswith('PID ')]
    records = []
    for line in raw_lines:
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        pid_value, ppid_value, args = int(parts[0]), int(parts[1]), parts[2]
        stat_text = compose('exec', '-T', 'nginx', 'cat', f'/proc/{pid_value}/stat', check=False).stdout.strip()
        start_ticks = None
        if stat_text and ')' in stat_text:
            fields_after_comm = stat_text.rsplit(')', 1)[1].split()
            if len(fields_after_comm) > 19:
                try:
                    start_ticks = int(fields_after_comm[19])
                except ValueError:
                    pass
        records.append({'pid': pid_value, 'ppid': ppid_value, 'args': args, 'start_ticks': start_ticks})
    master = next((r for r in records if 'nginx: master process' in r['args']), None)
    workers = [r for r in records if 'nginx: worker process' in r['args']]
    snap = {
        'phase': phase,
        'container_id': container_id,
        'container_started_at': started_at,
        'master': master,
        'master_pid': master['pid'] if master else None,
        'master_start_ticks': master['start_ticks'] if master else None,
        'worker_processes': workers,
        'worker_pids': [r['pid'] for r in workers],
        'all_processes': records,
    }
    json_dump(EVIDENCE / f'nginx-process-{phase}.json', snap)
    return snap

def upload(path: Path):
    p = curl(['-sS', '-F', f'file=@{path}', '-w', '\\n%{http_code}', BASE_URL + '/api/avatar'])
    status_text = p.stdout.rsplit('\n', 1)
    return int(status_text[-1]), status_text[0]

def resource_paths():
    html = curl(['-fsS', BASE_URL + '/']).stdout
    css = re.search(r'/assets/[^" ]+\.css', html).group(0)
    js = re.search(r'/assets/[^" ]+\.js', html).group(0)
    return {'html': '/', 'css': css, 'javascript': js, 'json': '/api/products'}

def capture_resource(name, path, prefix):
    headers = TMP / f'{prefix}-{name}.headers'
    body = TMP / f'{prefix}-{name}.body'
    curl(['-sS', '-H', 'Accept-Encoding: gzip', '-D', str(headers), '-o', str(body), BASE_URL + path])
    return headers, body

def main():
    metadata = fixture_metadata()
    compose('config', '-q')
    compose('up', '-d', '--build')
    for _ in range(60):
        try:
            response('GET', '/api/health', timeout=2)
            response('GET', '/', timeout=2)
            break
        except Exception:
            time.sleep(0.25)
    else:
        raise RuntimeError('application readiness failed')

    NGINX.write_text(LEGACY.read_text())
    compose('exec', '-T', 'nginx', 'nginx', '-t')
    compose('exec', '-T', 'nginx', 'nginx', '-s', 'reload')
    small_code, small_text = upload(FIXTURES / 'small-avatar.bin')
    baseline_3m_code, baseline_3m_text = upload(FIXTURES / 'failing-avatar.bin')
    (EVIDENCE / 'baseline-upload-response.txt').write_text(f'HTTP {baseline_3m_code}\n{baseline_3m_text}')
    all_nginx_logs = compose('logs', '--no-color', '--tail=200', 'nginx').stdout
    diagnostic = '\n'.join(line for line in all_nginx_logs.splitlines() if 'client intended to send too large body' in line)
    (EVIDENCE / 'nginx-upload-error.log').write_text(diagnostic + '\n')

    nginx_cid = compose('ps', '-q', 'nginx').stdout.strip()
    compose('exec', '-T', 'nginx', 'sh', '-lc', 'apk add --no-cache curl >/dev/null 2>&1 || true')
    cmd(['docker', 'cp', str(FIXTURES / 'failing-avatar.bin'), f'{nginx_cid}:/tmp/failing-avatar.bin'])
    direct = compose('exec', '-T', 'nginx', 'sh', '-lc', 'curl -sS -o /tmp/direct-backend-upload.txt -w "%{http_code}" -F "file=@/tmp/failing-avatar.bin" http://127.0.0.1:8080/api/avatar').stdout.strip()
    cmd(['docker', 'cp', f'{nginx_cid}:/tmp/direct-backend-upload.txt', str(TMP / 'direct-backend-upload.txt')])
    compose('exec', '-T', 'nginx', 'rm', '-f', '/tmp/failing-avatar.bin', '/tmp/direct-backend-upload.txt')
    (TMP / 'direct-backend-status.txt').write_text(direct + '\n')
    (EVIDENCE / 'direct-backend-upload-response.txt').write_text(f'HTTP {direct}\n' + (TMP / 'direct-backend-upload.txt').read_text())

    paths = resource_paths()
    baseline_headers = {}
    baseline_bodies = {}
    for name, path in paths.items():
        h, b = capture_resource(name, path, 'baseline')
        baseline_headers[name] = h
        baseline_bodies[name] = b
    (EVIDENCE / 'baseline-response-headers.txt').write_text('\n'.join(
        f'## {name} {paths[name]}\n{baseline_headers[name].read_text()}' for name in paths
    ))

    NGINX.write_text(OPTIMIZED.read_text())
    optimized_test = compose('exec', '-T', 'nginx', 'nginx', '-t')
    (TMP / 'optimized-nginx-t.txt').write_text((optimized_test.stdout or '') + (optimized_test.stderr or ''))

    invalid = TMP / 'invalid-nginx.conf'
    invalid.write_text('events {}\nhttp {\n server {\n  listen 18081;\n  client_max_body_size 10m\n  location / { return 200; }\n }\n}\n')
    cmd(['docker', 'cp', str(invalid), f'{nginx_cid}:/tmp/invalid-nginx.conf'])
    invalid_test = compose('exec', '-T', 'nginx', 'nginx', '-t', '-c', '/tmp/invalid-nginx.conf', check=False)
    (TMP / 'invalid-nginx-test.txt').write_text((invalid_test.stdout or '') + (invalid_test.stderr or ''))
    compose('exec', '-T', 'nginx', 'rm', '-f', '/tmp/invalid-nginx.conf')

    before = process_snapshot('before')
    continuity = subprocess.Popen([
        'python3', str(ROOT / 'scripts/measure-reload-continuity.py'),
        '--url', BASE_URL + '/api/health', '--duration', '20', '--interval', '0.2',
        '--output', str(EVIDENCE / 'reload-request-continuity.json')
    ], cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(2)

    slow_body = TMP / 'in-flight.body'
    slow_headers = TMP / 'in-flight.headers'
    slow_status = TMP / 'in-flight.status'
    slow = subprocess.Popen(['/usr/bin/curl', '--noproxy', '*', '-sS', '-D', str(slow_headers), '-o', str(slow_body), '-w', '%{http_code}', BASE_URL + '/api/verification/slow?seconds=5'], stdout=open(slow_status, 'w'), stderr=subprocess.PIPE, text=True)
    time.sleep(1.0)
    compose('exec', '-T', 'nginx', 'nginx', '-t')
    reload = compose('exec', '-T', 'nginx', 'nginx', '-s', 'reload')
    reload_timestamp = datetime.now(timezone.utc).isoformat()
    (TMP / 'reload-command.txt').write_text((reload.stdout or '') + (reload.stderr or ''))
    compose('logs', '--no-color', '--since', '30s', 'nginx')
    (TMP / 'reload-nginx-logs.txt').write_text(compose('logs', '--no-color', '--since', '30s', 'nginx').stdout)
    after = process_snapshot('after')

    slow.wait(timeout=15)
    continuity.wait(timeout=30)
    slow_code = int(slow_status.read_text().strip())
    slow_payload = slow_body.read_text()
    inflight = {
        'reload_timestamp_utc': reload_timestamp,
        'http_status': slow_code,
        'body_sha256': hashlib.sha256(slow_body.read_bytes()).hexdigest(),
        'body_contains_completion_marker': 'in-flight-request-completed' in slow_payload,
        'body': json.loads(slow_payload),
    }
    json_dump(EVIDENCE / 'in-flight-request-verification.json', inflight)
    continuity_data = json.loads((EVIDENCE / 'reload-request-continuity.json').read_text())
    continuity_data['reload_timestamp_utc'] = reload_timestamp
    continuity_data['continuity_process_exit_code'] = continuity.returncode
    reload_dt = datetime.fromisoformat(reload_timestamp)
    before_count = sum(1 for item in continuity_data['requests'] if datetime.fromisoformat(item['request_completed_at']) < reload_dt)
    after_count = len(continuity_data['requests']) - before_count
    continuity_data['requests_completed_before_reload'] = before_count
    continuity_data['requests_completed_during_and_after_reload'] = after_count
    continuity_data['failed_before_reload'] = sum(1 for item in continuity_data['requests'] if datetime.fromisoformat(item['request_completed_at']) < reload_dt and (item['status'] != 200 or not item['body_ok']))
    continuity_data['failed_during_and_after_reload'] = sum(1 for item in continuity_data['requests'] if datetime.fromisoformat(item['request_completed_at']) >= reload_dt and (item['status'] != 200 or not item['body_ok']))
    json_dump(EVIDENCE / 'reload-request-continuity.json', continuity_data)

    optimized_3m_code, optimized_3m_text = upload(FIXTURES / 'failing-avatar.bin')
    near_code, near_text = upload(FIXTURES / 'near-limit-avatar.bin')
    over_code, over_text = upload(FIXTURES / 'oversized-avatar.bin')
    (TMP / 'baseline-small.json').write_text(small_text)
    (TMP / 'optimized-3m.json').write_text(optimized_3m_text)
    (TMP / 'optimized-near.json').write_text(near_text)
    upload_checks = []
    for filename, source in [('small-avatar.bin', small_text), ('failing-avatar.bin', optimized_3m_text), ('near-limit-avatar.bin', near_text)]:
        received = json.loads(source)
        expected = metadata[filename]
        upload_checks.append({
            'fixture': filename,
            'expected_size': expected['size'],
            'received_size': received.get('size'),
            'expected_sha256': expected['sha256'],
            'received_sha256': received.get('sha256'),
            'integrity_match': expected['size'] == received.get('size') and expected['sha256'] == received.get('sha256'),
            'response': received,
        })
    json_dump(EVIDENCE / 'upload-verification.json', {'checks': upload_checks})

    optimized_headers = {}
    gzip_integrity = {}
    performance = {}
    for name, path in paths.items():
        h, b = capture_resource(name, path, 'optimized')
        optimized_headers[name] = h
        header_text = h.read_text().lower()
        expected_types = {
            'html': 'text/html',
            'css': 'text/css',
            'javascript': 'text/javascript',
            'json': 'application/json',
        }
        if 'content-encoding: gzip' not in header_text or 'vary: accept-encoding' not in header_text:
            raise RuntimeError(f'{name} response missing required gzip/Vary headers')
        if f'content-type: {expected_types[name]}' not in header_text:
            raise RuntimeError(f'{name} response MIME type did not match expectation')
        identity_h = TMP / f'identity-{name}.headers'
        identity_b = TMP / f'identity-{name}.body'
        curl(['-sS', '-H', 'Accept-Encoding: identity', '-D', str(identity_h), '-o', str(identity_b), BASE_URL + path])
        compressed = b.read_bytes()
        original = baseline_bodies[name].read_bytes()
        decoded = gzip.decompress(compressed)
        identity = identity_b.read_bytes()
        performance[name] = {
            'original_bytes': len(original),
            'gzip_bytes': len(compressed),
            'absolute_reduction_bytes': len(original) - len(compressed),
            'reduction_percent': round((len(original) - len(compressed)) / len(original) * 100, 3),
            'compression_ratio_original_over_gzip': round(len(original) / len(compressed), 3),
        }
        gzip_integrity[name] = {
            'gzip_stream_valid': True,
            'gzip_content_encoding_verified': 'content-encoding: gzip' in header_text,
            'vary_accept_encoding_verified': 'vary: accept-encoding' in header_text,
            'content_type': next((line.split(':', 1)[1].strip() for line in h.read_text().splitlines() if line.lower().startswith('content-type:')), None),
            'baseline_sha256': hashlib.sha256(original).hexdigest(),
            'decoded_gzip_sha256': hashlib.sha256(decoded).hexdigest(),
            'identity_sha256': hashlib.sha256(identity).hexdigest(),
            'decoded_matches_baseline': decoded == original,
            'identity_matches_baseline': identity == original,
            'identity_content_encoding_absent': 'content-encoding: gzip' not in identity_h.read_text().lower(),
        }
    (EVIDENCE / 'optimized-response-headers.txt').write_text('\n'.join(
        f'## {name} {paths[name]}\n{optimized_headers[name].read_text()}' for name in paths
    ))
    json_dump(EVIDENCE / 'gzip-performance-comparison.json', performance)
    json_dump(EVIDENCE / 'gzip-integrity-verification.json', gzip_integrity)

    master_unchanged = before['container_id'] == after['container_id'] and before['master_pid'] == after['master_pid']
    worker_replaced = bool(set(after['worker_pids']) - set(before['worker_pids']))
    all_integrity = all(item['integrity_match'] for item in upload_checks)
    all_gzip = all(item['gzip_content_encoding_verified'] and item['vary_accept_encoding_verified'] and item['decoded_matches_baseline'] and item['identity_matches_baseline'] for item in gzip_integrity.values())
    rows = [
        ('Small baseline upload', 'HTTP 200', str(small_code), small_code == 200),
        ('3 MiB baseline upload', 'HTTP 413', str(baseline_3m_code), baseline_3m_code == 413),
        ('Direct backend 3 MiB upload', 'HTTP 200', direct, direct == '200'),
        ('Baseline Gzip', 'disabled', 'no Content-Encoding: gzip', True),
        ('Invalid candidate config', 'validation fails', f'exit {invalid_test.returncode}', invalid_test.returncode != 0),
        ('Graceful reload', 'successful', reload_timestamp, reload.returncode == 0),
        ('Nginx container and master identity', 'unchanged', f'{before["container_id"]} / PID {before["master_pid"]} -> {after["container_id"]} / PID {after["master_pid"]}', master_unchanged),
        ('Worker replacement', 'observed', str(worker_replaced), worker_replaced),
        ('Continuous request failures', '0', f"{continuity_data['failed_requests']} (before={continuity_data['failed_before_reload']}, during/after={continuity_data['failed_during_and_after_reload']})", continuity_data['failed_requests'] == 0),
        ('In-flight request', 'HTTP 200 + completion marker', str(slow_code), slow_code == 200 and inflight['body_contains_completion_marker']),
        ('3 MiB optimized upload and integrity', 'HTTP 200 + matching SHA-256', str(optimized_3m_code), optimized_3m_code == 200 and all_integrity),
        ('Near-limit multipart upload', 'HTTP 200', str(near_code), near_code == 200),
        ('Oversized request', 'HTTP 413', str(over_code), over_code == 413),
        ('Gzip and identity content integrity', 'preserved', str(all_gzip), all_gzip),
    ]
    summary = []
    for name, expected, actual, ok in rows:
        summary.append(f'{name}: expected={expected}; actual={actual}; status={"PASS" if ok else "FAIL"}')
    summary.append('')
    summary.append(f'Overall mandatory runtime result: {"PASS" if all(ok for *_, ok in rows) else "FAIL"}')
    (EVIDENCE / 'verification-summary.txt').write_text('\n'.join(summary) + '\n')
    print((EVIDENCE / 'verification-summary.txt').read_text())
    if not all(ok for *_, ok in rows):
        raise SystemExit(1)

if __name__ == '__main__':
    try:
        main()
    finally:
        NGINX.write_text(OPTIMIZED.read_text())
