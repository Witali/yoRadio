"""Exercise guest/host HTTP deadlines with actual bounded loopback transfers."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
import unittest

from qemu_http import guest_http, HttpDeadlineExceeded


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.entered, self.release = threading.Event(), threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *args):
                pass

            def do_GET(self):
                self.rfile.read(int(self.headers.get('Content-Length', '0')))
                try:
                    if self.path == '/body':
                        self.send_response(200)
                        self.send_header('Transfer-Encoding', 'chunked')
                        self.end_headers()
                        self.wfile.write(b'1\r\nA\r\n'); self.wfile.flush()
                        owner.entered.set(); owner.release.wait(2)
                        self.wfile.write(b'1\r\nB\r\n0\r\n\r\n')
                    else:
                        if self.path == '/hold':
                            owner.entered.set(); owner.release.wait(2)
                        body = b'0123456789' if self.path == '/large' else b'OK'
                        self.send_response(400 if self.path == '/bad' else 200)
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers(); self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass

            do_POST = do_GET

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.release.set(); self.server.shutdown(); self.server.server_close(); self.thread.join(2)
        self.assertFalse(any(t.name == 'qemu-http' for t in threading.enumerate()))

    def test_slow_host_response_within_guest_budget(self):
        start = time.monotonic()
        timer = threading.Timer(.2, self.release.set); timer.start()
        try:
            status, data, timing = guest_http(self.url, '/hold', None,
                lambda: (time.monotonic() - start) / 100, guest_limit=.05, wall_limit=2)
        finally:
            timer.cancel(); timer.join()
        self.assertEqual((status, data), (200, b'OK'))
        self.assertGreater(timing['wall_seconds'], .05)
        self.assertLess(timing['guest_seconds'], .05)

    def test_guest_deadline_while_waiting_for_headers(self):
        with self.assertRaises(HttpDeadlineExceeded) as captured:
            guest_http(self.url, '/hold', None, lambda: 21 if self.entered.is_set() else 0,
                       wall_limit=2)
        self.assertEqual(captured.exception.clock, 'guest')

    def test_guest_deadline_while_reading_chunked_body(self):
        with self.assertRaises(HttpDeadlineExceeded) as captured:
            guest_http(self.url, '/body', None, lambda: 7 if self.entered.is_set() else 0,
                       guest_limit=6, wall_limit=2)
        self.assertEqual(captured.exception.clock, 'guest')

    def test_host_watchdog_with_frozen_guest_clock(self):
        with self.assertRaises(HttpDeadlineExceeded) as captured:
            guest_http(self.url, '/hold', None, lambda: 0, wall_limit=.15)
        self.assertEqual(captured.exception.clock, 'host')
        self.assertEqual(captured.exception.guest_seconds, 0)

    def test_error_response_remains_visible_to_caller(self):
        status, data, _ = guest_http(self.url, '/bad', {'value': 1}, lambda: 0)
        self.assertEqual((status, data), (400, b'OK'))

    def test_response_size_limit(self):
        with self.assertRaisesRegex(ValueError, 'Oversized'):
            guest_http(self.url, '/large', None, lambda: 0, response_limit=4)
        self.assertEqual(guest_http(self.url, '/ok', None, lambda: 0, response_limit=2)[:2], (200, b'OK'))

    def test_non_loopback_destination_rejected(self):
        with self.assertRaisesRegex(ValueError, 'loopback'):
            guest_http('http://example.invalid:80', '/ok', None, lambda: 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DeadlineTests))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(passed=result.wasSuccessful(), cases=result.testsRun,
        failures=len(result.failures), errors=len(result.errors))) + '\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    main()
