"""Bound local guest HTTP by guest latency and an independent host watchdog."""
import http.client
import json
import math
import socket
import threading
import time
from urllib.parse import urlsplit

GUEST_HTTP_LIMIT = 20
HOST_WATCHDOG_LIMIT = 120


class HttpDeadlineExceeded(TimeoutError):
    """Distinguish a guest service failure from a stalled host/emulator clock."""
    def __init__(self, clock, wall_seconds, guest_seconds):
        self.clock, self.wall_seconds, self.guest_seconds = clock, wall_seconds, guest_seconds
        super().__init__(f'HTTP {clock} deadline exceeded ({guest_seconds:.3f} guest s, {wall_seconds:.3f} host s)')


def guest_http(url, path, payload, read_guest_seconds, *, content_type='application/json',
               guest_limit=GUEST_HTTP_LIMIT, wall_limit=HOST_WATCHDOG_LIMIT, response_limit=262144):
    """Use one request, no retries, and enforce both limits through the whole body.

    QEMU icount time can run much slower than wall time. A fixed host socket
    timeout must not declare a normally progressing flash/codec job stuck.
    Only the caller reads QMP; the I/O thread cannot race that connection.
    """
    endpoint = urlsplit(url)
    if (endpoint.scheme != 'http' or endpoint.hostname != '127.0.0.1' or not endpoint.port or
            endpoint.username is not None or endpoint.password is not None):
        raise ValueError('Only an explicit owned loopback HTTP endpoint is allowed')
    if not path.startswith('/') or '\r' in path or '\n' in path:
        raise ValueError('Expected a relative HTTP request target')
    if not all(math.isfinite(value) and value > 0 for value in (guest_limit, wall_limit)) or response_limit < 1:
        raise ValueError('Expected positive bounded HTTP budgets')
    body = json.dumps(payload, separators=(',', ':')).encode() if isinstance(payload, dict) else payload
    started_wall, started_guest = time.monotonic(), read_guest_seconds()
    done, cancelled = threading.Event(), threading.Event()
    lock, active, result = threading.Lock(), [], {}

    def transfer():
        connection = http.client.HTTPConnection(endpoint.hostname, endpoint.port, timeout=min(5, wall_limit))
        try:
            connection.connect()
            with lock:
                if cancelled.is_set():
                    return
                # Keep the socket even when HTTPConnection relinquishes it for
                # a Connection: close response, so cancellation also wakes read().
                active.append(connection.sock)
                connection.sock.settimeout(wall_limit)
            connection.request('GET' if payload is None else 'POST', path, body,
                {'Origin': url, 'Content-Type': content_type, 'Connection': 'close'})
            with connection.getresponse() as response:
                data = response.read(response_limit + 1)
                if len(data) > response_limit:
                    raise ValueError('Oversized guest response')
                result.update(status=response.status, data=data)
        except Exception as error:
            result['error'] = error
        finally:
            connection.close()
            done.set()

    def abort():
        cancelled.set()
        with lock:
            for stream in active:
                try:
                    stream.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        if not done.wait(6):
            raise RuntimeError('HTTP I/O thread did not stop after cancellation')

    worker = threading.Thread(target=transfer, name='qemu-http', daemon=True)
    worker.start()
    try:
        while True:
            finished = done.wait(.05)
            wall_elapsed = time.monotonic() - started_wall
            guest_elapsed = read_guest_seconds() - started_guest
            if not math.isfinite(guest_elapsed) or guest_elapsed < 0:
                raise ValueError('Guest HTTP clock moved backwards or became invalid')
            if guest_elapsed > guest_limit:
                raise HttpDeadlineExceeded('guest', wall_elapsed, guest_elapsed)
            if wall_elapsed > wall_limit:
                raise HttpDeadlineExceeded('host', wall_elapsed, guest_elapsed)
            if finished:
                if 'error' in result:
                    raise result['error']
                return result['status'], result['data'], dict(guest_seconds=guest_elapsed, wall_seconds=wall_elapsed)
    finally:
        if not done.is_set():
            abort()
        worker.join(1)
        if worker.is_alive():
            raise RuntimeError('HTTP I/O thread did not exit')
