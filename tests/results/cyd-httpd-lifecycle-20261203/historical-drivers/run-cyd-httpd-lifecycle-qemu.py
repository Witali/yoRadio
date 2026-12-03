"""Exercise real CYD HTTPD stop/restart with two WS/WSS peers in owned QEMU.

Run only against an explicitly staged diagnostic build. This isn't a physical
board/COM runner. Keys, composed flash, NVS and raw logs remain in retained OS
temporary storage; output contains a sanitized report and PRIVATE-LOCATION.json.
Cycles count live-server -> real SDK stop iterations; cycle 2+ starts via UART R.
"""
import argparse
from collections import deque
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
QEMU_SHA256 = '28068f674d06c4322aa72989756d7dd3734bb0d06c4aa1acf21b919ccb3465f4'
NVS_GENERATOR_SHA256 = '09c91c6c6ab70a732628150d2a035007729a38624874df8e64dc0c0687619fb9'
TLS_PACKER_SHA256 = 'e9986a083e0e08de45662b3012b6e3c912f2ace75dce33676e012f749615e6f8'
WEBSOCKETS_VERSION = '17.0.1'
WEBSOCKETS_SYNC_SHA256 = '51dc90e9d211767c4e6f48d8037b1bb9d29969f780be77de713899883b0096f0'
PREFIX = 'CYD_HTTPD_LIFECYCLE '
FATAL = re.compile(r'Guru Meditation|assert failed:|abort\(\) was called|watchdog got triggered|'
                   r'SPIFFS mount failed|Audio service failed|Web server failed|'
                   r'opencores\.emac: no mem for receive buffer', re.I)
PHASES = {'ready', 'snapshot', 'started', 'stopped', 'stop-failed'}
COUNTERS = ('sequence', 'starts', 'stops', 'injected_stop_failures', 'clients', 'sockets', 'tasks',
            'async_requests', 'free_internal', 'largest_internal', 'allocated_blocks',
            'tcp_active', 'tcp_timewait', 'allocation_failures', 'uptime_us')
MEMORY = ('free_internal', 'largest_internal', 'allocated_blocks', 'tasks')
BOOT_TIMEOUT = 60.0
COMMAND_TIMEOUT = 20.0
TCP_CLEANUP_TIMEOUT = 150.0
PEER_TIMEOUT = 12.0


class CheckFailed(RuntimeError):
    pass


def require(value, category):
    if not value:
        raise CheckFailed(category)


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate-json-key')
        result[key] = value
    return result


def decode_json(raw):
    return json.loads(raw, object_pairs_hook=no_duplicates)


def fresh_output(path):
    path = Path(path).absolute()
    require(path.is_relative_to(ROOT / '.build') and path != ROOT / '.build' and path.resolve() == path,
            'output-must-be-canonical-task-build-directory')
    require(not path.exists(), 'output-already-exists')
    return path


def private_directory():
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    require(not parent.is_relative_to(ROOT) and not parent.is_relative_to(ROOT.parents[1]), 'temp-directory-is-in-project')
    require(not any((p / '.git').exists() for p in (parent, *parent.parents)), 'temp-directory-is-in-a-repository')
    result = Path(tempfile.mkdtemp(prefix='yoradio-httpd-lifecycle-', dir=parent))
    if os.name != 'nt':
        result.chmod(0o700)
    return result


def write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)


def flash_parts(build):
    """Same checked 4MiB staged layout as run-cyd-full-app-openeth.flash_parts."""
    spec = decode_json((build / 'flasher_args.json').read_bytes())
    require(spec['extra_esptool_args']['chip'] == 'esp32' and spec['flash_settings']['flash_size'] == '4MB',
            'expected-classic-esp32-four-MiB-layout')
    flash = bytearray(b'\xff' * (4 * 1024 * 1024)); parts = []; end = 0
    roles = {0x1000: 'bootloader', 0x8000: 'partition-table', 0xe000: 'ota-seed', 0x10000: 'application', 0x370000: 'assets'}
    for address, name in sorted((int(offset, 0), name) for offset, name in spec['flash_files'].items()):
        source = (build / name).resolve(strict=True)
        require(source.is_relative_to(build), 'flash-part-outside-staged-build')
        data = source.read_bytes()
        require(end <= address < address + len(data) <= len(flash), 'invalid-or-overlapping-flash-extent')
        end = address + len(data); flash[address:end] = data
        require(address in roles, 'unexpected-flash-part')
        parts.append(dict(role=roles[address], offset=address, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    require({p['offset'] for p in parts} == set(roles), 'unexpected-five-part-layout')
    require(flash[0x9000:0xe000] == b'\xff' * 0x5000, 'NVS-region-not-erased')
    return flash, parts


def validate_config(config):
    expected = {'IDF_TARGET': 'esp32', 'ETH_USE_OPENETH': True, 'FREERTOS_UNICORE': False,
                'ESP_DEFAULT_CPU_FREQ_MHZ': 240, 'YORADIO_NATIVE_AUDIO_OUTPUT_DAC': True,
                'YORADIO_NATIVE_AUDIO_OUTPUT_PDM': False, 'YORADIO_NATIVE_AUDIO_OUTPUT_LEGACY_DAC': False,
                'LWIP_TCP_MSL': 60000, 'ESP_TASK_WDT_TIMEOUT_S': 5, 'ESP_INT_WDT_TIMEOUT_MS': 300}
    require(all(k in config and type(config[k]) is type(v) and config[k] == v for k, v in expected.items()),
            'unexpected-diagnostic-core-DAC-watchdog-or-MSL-policy')


def sdk_nvs_generator():
    relative = Path('.idf/v6.0.2/components/nvs_flash/nvs_partition_generator/nvs_partition_gen.py')
    candidates = [p / relative for p in (ROOT, *ROOT.parents) if (p / relative).is_file()]
    require(len(candidates) == 1 and digest(candidates[0]) == NVS_GENERATOR_SHA256, 'pinned-NVS-generator-required')
    return candidates[0]


class StrictEOFContext(ssl.SSLContext):
    def wrap_socket(self, *args, **kwargs):
        kwargs['suppress_ragged_eofs'] = False
        return super().wrap_socket(*args, **kwargs)


def certificate_window(now):
    require(now.tzinfo is not None, 'UTC-certificate-clock-required')
    return now - timedelta(minutes=5), now + timedelta(days=2)


def fresh_tls(private):
    # Imported only for an actual explicitly requested WSS run.
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    now = datetime.now(timezone.utc); before, after = certificate_window(now)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Local CYD lifecycle test CA')])
    ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(before).not_valid_after(after)
          .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
          .sign(ca_key, hashes.SHA256()))
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    leaf = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'localhost')]))
            .issuer_name(ca_name).public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(before).not_valid_after(after)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost'), x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(ca_key, hashes.SHA256()))
    write_private(private / 'ca.pem', ca.public_bytes(serialization.Encoding.PEM))
    write_private(private / 'server.pem', leaf.public_bytes(serialization.Encoding.PEM))
    write_private(private / 'server-key.pem', key.private_bytes(serialization.Encoding.PEM,
                  serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
    packer = ROOT / 'idf/components/native_web_transport/tools/pack_tls_bundle.py'
    require(digest(packer) == TLS_PACKER_SHA256, 'pinned-TLS-packer-required')
    with (private / 'NVS-generation.log').open('xb') as log:
        subprocess.run([sys.executable, '-B', str(packer), '--certificate', str(private / 'server.pem'),
                        '--key', str(private / 'server-key.pem'), '--format', 'nvs-csv', '--output', str(private / 'tls.csv')],
                       cwd=private, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=30)
        subprocess.run([sys.executable, '-B', str(sdk_nvs_generator()), 'generate', str(private / 'tls.csv'),
                        str(private / 'nvs.bin'), '0x5000'], cwd=private, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=30)
    nvs = (private / 'nvs.bin').read_bytes(); require(len(nvs) == 0x5000, 'generated-NVS-size')
    context = StrictEOFContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_2
    context.load_verify_locations(cafile=private / 'ca.pem')
    require(context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED, 'strict-host-TLS-verification-required')
    return nvs, context, dict(fresh_identity=True, RSA_bits=2048, key_format='unencrypted-PKCS1-private-only',
                             not_before_UTC=before.isoformat(), not_after_UTC=after.isoformat(),
                             CA_name_date_verification=True, ragged_EOF_suppressed=False)


def validate_marker(value):
    require(type(value) is dict and set(value) == set(COUNTERS) | {'phase', 'result', 'live', 'secure', 'tcp_sample_ok'}, 'fixture-marker-schema')
    require(value['phase'] in PHASES and type(value['result']) is int, 'fixture-marker-phase-result')
    require(all(type(value[k]) is int and value[k] >= 0 for k in COUNTERS), 'fixture-marker-counter-types')
    require(all(type(value[k]) is bool for k in ('live', 'secure', 'tcp_sample_ok')), 'fixture-marker-boolean-types')
    # Invalid samples contain placeholder counts. Never use those as zero-PCB proof.
    require(value['tcp_sample_ok'], 'fixture-TCP-sample-invalid')
    require(value['sequence'] > 0 and 0 < value['largest_internal'] <= value['free_internal'], 'fixture-marker-memory')
    return value


class MarkerSequence:
    def __init__(self):
        self.sequence = 0; self.uptime = -1

    def accept(self, value):
        value = validate_marker(value)
        require(value['sequence'] == self.sequence + 1 and value['uptime_us'] > self.uptime, 'stale-or-reset-fixture-sequence')
        self.sequence = value['sequence']; self.uptime = value['uptime_us']
        return value


class Guest:
    def __init__(self, process, private):
        self.process = process; self.private = private; self.offset = 0; self.partial = b''
        self.sequence = MarkerSequence(); self.events = deque(); self.joined = False; self.forced_kill = False

    def ensure_running(self):
        require(self.process.poll() is None, 'owned-guest-ended-before-checks')
        data = (self.private / 'qemu.log').read_bytes()
        require(len(data) <= 8 * 1024 * 1024, 'private-guest-log-limit')
        incoming = self.partial + data[self.offset:]; self.offset = len(data)
        lines = incoming.split(b'\n'); self.partial = lines.pop()
        require(len(self.partial) < 65536, 'private-guest-line-limit')
        for raw in lines:
            line = raw.decode('utf-8', errors='replace').strip()
            require(not FATAL.search(line), 'guest-fatal-diagnostic')
            position = line.find(PREFIX)
            if position >= 0:
                require(len(self.events) < 64, 'fixture-marker-backlog')
                self.events.append(self.sequence.accept(decode_json(line[position + len(PREFIX):])))

    def wait_marker(self, phase, after=0, timeout=COMMAND_TIMEOUT):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.ensure_running()
            while self.events:
                event = self.events.popleft()
                if event['sequence'] > after:
                    require(event['phase'] == phase, 'unexpected-fixture-command-phase')
                    return event
            time.sleep(0.05)
        raise CheckFailed('fixture-command-timeout')

    def command(self, command, phase, timeout=COMMAND_TIMEOUT):
        require(command in ('P', 'S', 'R', 'F'), 'fixture-UART-command-only')
        self.ensure_running(); after = self.sequence.sequence
        self.process.stdin.write(command.encode('ascii')); self.process.stdin.flush()
        return self.wait_marker(phase, after, timeout)

    def stop_process(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.forced_kill = True; self.process.kill(); self.process.wait(timeout=8)
        else:
            self.process.wait(timeout=1)
        self.joined = self.process.poll() is not None
        if self.process.stdin:
            self.process.stdin.close()
        return dict(joined=self.joined, forced_kill=self.forced_kill, exit_code=self.process.returncode,
                    action='terminate-owned-guest-after-checks')


def phase_counters(marker, cycle, failures=1):
    require(marker['starts'] == cycle and marker['stops'] == cycle - 1 and marker['injected_stop_failures'] == failures, 'lifecycle-counter-mismatch')


def require_live(marker, transport, clients):
    require(marker['live'] is True and marker['secure'] is (transport == 'wss') and marker['clients'] == clients
            and marker['async_requests'] == 0 and marker['allocation_failures'] == 0, 'live-server-owner-state')


def require_stopped(marker, cycle, failures=1):
    require(marker['result'] == 0 and marker['starts'] == cycle and marker['stops'] == cycle
            and marker['injected_stop_failures'] == failures, 'real-SDK-stop-count-result')
    require(not marker['live'] and not marker['secure'] and marker['clients'] == 0 and marker['sockets'] == 0
            and marker['async_requests'] == 0 and marker['allocation_failures'] == 0, 'stopped-owner-resource-state')


def require_injected_failure(before, failed, transport, cycle):
    phase_counters(failed, cycle)
    require(failed['result'] == -1 and failed['injected_stop_failures'] == before['injected_stop_failures'] + 1,
            'exact-before-SDK-injected-ESP-FAIL-required')
    require(failed['starts'] == before['starts'] and failed['stops'] == before['stops'],
            'injected-failure-changed-real-start-stop-counts')
    # Graceful WS close precedes the injected SDK failure. Clients/sockets may
    # disappear, while the live HTTPD handle, workers and TLS identity stay owned.
    require(failed['live'] is True and failed['secure'] is (transport == 'wss')
            and failed['async_requests'] == 0 and failed['allocation_failures'] == 0,
            'failed-stop-lost-live-server-or-credentials')
    require(failed['clients'] <= before['clients'] and failed['sockets'] <= before['sockets']
            and failed['tasks'] == before['tasks'],
            'failed-stop-discarded-owners')


def quiescent_tuple(marker):
    return tuple(marker[k] for k in MEMORY)


def wait_quiescent(guest, stopped, cycle, failures=1):
    validate_marker(stopped)
    deadline = time.monotonic() + TCP_CLEANUP_TIMEOUT; stable = 0; previous = None
    max_timewait = stopped['tcp_timewait']; max_active = stopped['tcp_active']; started = time.monotonic()
    while time.monotonic() < deadline:
        marker = guest.command('P', 'snapshot', timeout=min(COMMAND_TIMEOUT, max(0.1, deadline - time.monotonic())))
        validate_marker(marker)
        require_stopped(marker, cycle, failures)
        max_timewait = max(max_timewait, marker['tcp_timewait']); max_active = max(max_active, marker['tcp_active'])
        if marker['tcp_sample_ok'] and marker['tcp_active'] == 0 and marker['tcp_timewait'] == 0:
            current = quiescent_tuple(marker); stable = stable + 1 if current == previous else 1; previous = current
            if stable >= 3:
                return marker, dict(host_wait_seconds=round(time.monotonic() - started, 3), maximum_TCP_TIME_WAIT=max_timewait,
                                    maximum_TCP_active=max_active, final_TCP_active=0, final_TCP_TIME_WAIT=0, stable_samples=stable,
                                    MSL_milliseconds=60000, host_timeout_seconds=TCP_CLEANUP_TIMEOUT)
        else:
            stable = 0; previous = None
        time.sleep(min(0.5, max(0, deadline - time.monotonic())))
    raise CheckFailed('TCP-or-idle-resource-cleanup-timeout')


def http_get(port, uri, context, timeout=25):
    connection = (http.client.HTTPSConnection('127.0.0.1', port, context=context, timeout=timeout)
                  if context else http.client.HTTPConnection('127.0.0.1', port, timeout=timeout))
    try:
        connection.request('GET', uri, headers={'Connection': 'close', 'Accept-Encoding': 'identity'})
        response = connection.getresponse(); data = response.read(65537)
        require(response.status == 200 and len(data) <= 65536, 'real-WebUI-response-status-size')
        return data, response.getheader('Content-Encoding')
    finally:
        connection.close()


def validate_health(health, previous=None):
    require(type(health) is dict and type(health.get('schema')) is int and health['schema'] == 1
            and type(health.get('cores')) is int and health['cores'] == 2, 'health-schema-and-two-cores')
    require(type(health.get('boot_id')) is str and re.fullmatch('[0-9a-f]{16}', health['boot_id']), 'health-boot-identity-schema')
    require(all(type(health.get(k)) is int and health[k] >= 0 for k in ('uptime_ms', 'heap', 'largest', 'minimum_heap', 'tasks', 'allocation_failures')), 'health-integer-schema')
    require(0 < health['minimum_heap'] <= health['heap'] and 0 < health['largest'] <= health['heap'] and health['allocation_failures'] == 0, 'health-memory-allocation-gate')
    faults = (health['decoder_failure']['sequence'], health['stream_failure']['sequence'], health['output']['failures'])
    require(all(type(value) is int and value == 0 for value in faults), 'health-audio-faults')
    if previous is not None:
        require(health['boot_id'] == previous['boot_id'] and health['uptime_ms'] > previous['uptime_ms'], 'restart-reset-or-nonincreasing-uptime')
    return dict(schema=1, cores=2, uptime_ms=health['uptime_ms'], allocation_failures=0,
                boot_identity_stable=previous is None or health['boot_id'] == previous['boot_id'])


def valid_status(text):
    value = decode_json(text)
    require(type(value) is dict, 'WebSocket-object-required')
    if type(value.get('pong')) is int and value['pong'] == 1:
        return 'pong'
    if 'status' not in value:
        return 'other'
    status = value['status']
    require(type(status['audio']) is bool and type(status['generation']) is int and 0 <= status['generation'] <= 0xffffffff,
            'WebSocket-status-types')
    require(all(type(status[k]) is str for k in ('station', 'title', 'format')), 'WebSocket-status-string-types')
    payload = {p['id']: p['value'] for p in value['payload']}
    require(payload.get('meta') == status['title'] and payload.get('fmt') == status['format'], 'WebSocket-status-payload-consistency')
    return 'status'


def classify_end(recv_exc, secure, close_frame, sent_frame, server_initiated):
    """Retain abnormal closure categories, but only a healthy 1001 exchange passes."""
    if recv_exc is None:
        ending = dict(transport_end='EOF', TLS='clean-close-notify-EOF' if secure else 'not-used')
    elif isinstance(recv_exc, ssl.SSLEOFError):
        ending = dict(transport_end='TLS-ragged-EOF', TLS='unclean-EOF-without-close-notify')
    elif isinstance(recv_exc, ConnectionResetError):
        ending = dict(transport_end='TCP-reset', TLS='reset-without-clean-TLS-EOF' if secure else 'not-used')
    elif isinstance(recv_exc, ssl.SSLZeroReturnError):
        ending = dict(transport_end='EOF', TLS='clean-close-notify-EOF')
    elif isinstance(recv_exc, TimeoutError):
        ending = dict(transport_end='receive-timeout', TLS='not-proven' if secure else 'not-used')
    else:
        ending = dict(transport_end='unproven-socket-end', TLS='not-proven' if secure else 'not-used')
    received = getattr(close_frame, 'code', None); sent = getattr(sent_frame, 'code', None)
    received = int(received) if isinstance(received, int) and not isinstance(received, bool) else None
    sent = int(sent) if isinstance(sent, int) and not isinstance(sent, bool) else None
    healthy = (received == sent == 1001 and server_initiated is True and ending['transport_end'] == 'EOF'
               and (not secure or ending['TLS'] == 'clean-close-notify-EOF'))
    ending.update(received_Close_code=received, sent_Close_code=sent, server_initiated=server_initiated is True,
                  healthy=healthy, closure_category='healthy-going-away' if healthy else 'abnormal-fallback')
    return ending


def require_healthy_endings(endings):
    require(len(endings) == 2 and all(ending.get('healthy') is True for ending in endings),
            'healthy-server-Close1001-and-clean-transport-required')


class Peer:
    def __init__(self, client, secure):
        self.client = client; self.secure = secure; self.condition = threading.Condition()
        self.statuses = 0; self.pongs = 0; self.error = None; self.terminal = False; self.ending = None
        self.reader = threading.Thread(target=self._read, name='httpd-lifecycle-peer', daemon=True)
        self.reader.start()

    def _read(self):
        from websockets.exceptions import ConnectionClosed
        try:
            while True:
                try:
                    text = self.client.recv(timeout=0.25)
                except TimeoutError:
                    continue
                require(isinstance(text, str), 'WebSocket-binary-status-unexpected')
                kind = valid_status(text)
                with self.condition:
                    self.statuses += kind == 'status'; self.pongs += kind == 'pong'; self.condition.notify_all()
        except ConnectionClosed:
            try:
                ending = classify_end(self.client.recv_exc, self.secure, self.client.protocol.close_rcvd,
                                      self.client.protocol.close_sent, self.client.protocol.close_rcvd_then_sent)
                with self.condition:
                    self.ending = ending
            except Exception as error:
                self.error = type(error).__name__
        except Exception as error:
            self.error = type(error).__name__
        finally:
            with self.condition:
                self.terminal = True; self.condition.notify_all()

    def wait_status(self):
        deadline = time.monotonic() + PEER_TIMEOUT
        with self.condition:
            while not self.statuses:
                require(not self.terminal and self.error is None, 'peer-ended-before-status')
                remaining = deadline - time.monotonic(); require(remaining > 0, 'WebSocket-status-timeout')
                self.condition.wait(min(remaining, 0.25))

    def ping(self):
        with self.condition:
            target = self.pongs + 1
        self.client.send('ping')
        deadline = time.monotonic() + PEER_TIMEOUT
        with self.condition:
            while self.pongs < target:
                require(not self.terminal and self.error is None, 'peer-ended-before-application-pong')
                remaining = deadline - time.monotonic(); require(remaining > 0, 'application-pong-timeout')
                self.condition.wait(min(remaining, 0.25))

    def require_open(self):
        with self.condition:
            require(not self.terminal and self.error is None and self.statuses > 0 and self.pongs > 0, 'peer-not-live-at-stop-command')

    def joined_after_server_stop(self):
        self.reader.join(timeout=PEER_TIMEOUT)
        require(not self.reader.is_alive() and self.terminal and self.error is None and self.ending is not None, 'peer-missing-server-transport-termination')
        self.client.recv_events_thread.join(timeout=3)
        require(not self.client.recv_events_thread.is_alive(), 'library-peer-reader-not-joined')
        return dict(valid_statuses=self.statuses, application_pongs=self.pongs, **self.ending,
                    WebSocket_close_code=self.client.close_code, host_close_called=False, reader_joined=True)

    def emergency_cleanup(self):
        # Called only after the owned guest has joined. Never test evidence.
        self.client.close_socket(); self.reader.join(timeout=3); self.client.recv_events_thread.join(timeout=3)
        return not self.reader.is_alive() and not self.client.recv_events_thread.is_alive()


def wait_live_clients(guest, transport, clients, cycle, failures):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        marker = guest.command('P', 'snapshot')
        phase_counters(marker, cycle, failures)
        require(marker['result'] == 0 and marker['allocation_failures'] == 0 and marker['live'], 'live-snapshot-failure')
        if marker['clients'] == clients and marker['async_requests'] == 0:
            require_live(marker, transport, clients); return marker
        time.sleep(0.1)
    raise CheckFailed('live-client-or-static-drain-timeout')


def open_live_checks(guest, port, transport, context, expected_asset, previous_health, cycle, failures=None):
    from websockets.sync.client import connect
    health = decode_json(http_get(port, '/api/native/health', context)[0]); metadata = validate_health(health, previous_health)
    data, encoding = http_get(port, '/script.js', context)
    require(data == expected_asset and encoding == 'gzip', 'tracked-gzip-asset-mismatch')
    expected_failures = (0 if cycle == 1 else 1) if failures is None else failures
    wait_live_clients(guest, transport, 0, cycle, expected_failures)
    peers = []
    try:
        for _ in range(2):
            client = connect(f'{transport}://127.0.0.1:{port}/ws', ssl=context, compression=None, proxy=None,
                             open_timeout=12, close_timeout=2, ping_interval=None, max_size=5120, max_queue=4)
            peers.append(Peer(client, transport == 'wss'))
        for peer in peers:
            peer.wait_status(); peer.ping(); peer.require_open()
        live = wait_live_clients(guest, transport, 2, cycle, expected_failures)
        return health, metadata, peers, live
    except BaseException:
        # Ownership is returned to main even if the second handshake fails.
        guest.partial_peers = peers
        raise


def public_guard(value):
    if isinstance(value, dict):
        for item in value.values():
            public_guard(item)
    elif isinstance(value, list):
        for item in value:
            public_guard(item)
    elif isinstance(value, str):
        require(not re.search(r'(?i)[a-z]:[\\/]|/Users/|/home/|-----BEGIN|https?://[^\s/@]+@', value), 'private-value-in-public-report')


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    for name in ('build', 'qemu', 'rom', 'output'):
        result.add_argument('--' + name, type=Path, required=True)
    result.add_argument('--transport', choices=('ws', 'wss'), required=True)
    result.add_argument('--cycles', type=int, default=3)
    return result


def main(argv=None):
    args = parser().parse_args(argv); require(args.cycles >= 2, 'at-least-two-cycles-required')
    output = fresh_output(args.output); output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='cyd-httpd-lifecycle-qemu-v1', state='PREPARING', passed=False, transport=args.transport,
                  requested_cycles=args.cycles, completed_cycles=0, physical_tested=False, cycles=[],
                  fixture_scope='Diagnostic OpenETH; extra4096B owner task and preallocated TCP callback, not production RAM measurements',
                  host_proxy=False, WebSocket_compression=False, private_location_pointer='PRIVATE-LOCATION.json')
    private = None; guest = None; peers = []; log = None; stage = 'preparation'; checks_passed = False; cleanup_ok = True

    def save():
        public_guard(report)
        temporary = output / 'report.tmp'
        temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        temporary.replace(output / 'report.json')

    save()
    try:
        import websockets
        import websockets.sync.connection
        require(websockets.__version__ == WEBSOCKETS_VERSION and
                digest(Path(websockets.sync.connection.__file__)) == WEBSOCKETS_SYNC_SHA256,
                'reviewed-WebSocket-close-observer-version-required')
        report['WebSocket_observer'] = dict(version=WEBSOCKETS_VERSION,
                                          sync_source_sha256=WEBSOCKETS_SYNC_SHA256,
                                          TLS_scope='Server close_notify EOF; reciprocal TLS shutdown and FIN/ACK not observed')
        build, qemu, rom = (p.resolve(strict=True) for p in (args.build, args.qemu, args.rom))
        require(build.is_relative_to(ROOT / '.build') and rom.is_dir(), 'staged-build-and-ROM-directory-required')
        require(digest(qemu) == QEMU_SHA256, 'fixed-QEMU-executable-pin')
        config = decode_json((build / 'config/sdkconfig.json').read_bytes()); validate_config(config)
        expected_asset = (ROOT / 'yoRadio/data/www/script.js.gz').read_bytes()
        inventory = decode_json((build / 'fixture.json').read_bytes())
        require(inventory.get('www/script.js.gz') == hashlib.sha256(expected_asset).hexdigest(), 'staged-tracked-gzip-inventory')
        flash, parts = flash_parts(build); private = private_directory()
        pointer = dict(PRIVATE_NOT_FOR_PUBLICATION=True, directory=str(private),
                       contains='synthetic TLS keys, NVS, composed flash and raw logs; exclude this pointer and directory from publication')
        (output / 'PRIVATE-LOCATION.json').write_text(json.dumps(pointer, indent=2) + '\n', encoding='utf-8')
        context = None
        if args.transport == 'wss':
            nvs, context, report['TLS_identity_metadata'] = fresh_tls(private); flash[0x9000:0xe000] = nvs
        write_private(private / 'flash.bin', flash)
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
        command = [str(qemu), '-no-user-config', '-global', 'driver=ssi.esp32.spi,property=input-delay-ns,value=25',
                   '-audiodev', 'none,id=quiet', '-M', 'esp32,st7789=on,audiodev=quiet,dac-rate=48000', '-smp', '2',
                   '-L', str(rom), '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-no-reboot', '-snapshot',
                   '-nic', f'user,model=open_eth,restrict=on,hostfwd=tcp:127.0.0.1:{port}-:{443 if context else 80}',
                   '-drive', 'file=' + str(private / 'flash.bin').replace(',', ',,') + ',if=mtd,format=raw']
        report.update(state='RUNNING', qemu_sha256=QEMU_SHA256, source_runner_sha256=digest(Path(__file__)),
                      diagnostic_config_sha256=digest(build / 'config/sdkconfig.json'), input_flash_parts=parts,
                      expected_asset=dict(bytes=len(expected_asset), sha256=hashlib.sha256(expected_asset).hexdigest()),
                      guest_cores=2, DAC_rate=48000, loopback_only=True, restricted_OpenETH=True, unchanged_MSL_ms=60000)
        log = (private / 'qemu.log').open('xb')
        process = subprocess.Popen(command, cwd=private, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        guest = Guest(process, private); save(); stage = 'initial-ready'
        ready = guest.wait_marker('ready', timeout=BOOT_TIMEOUT)
        require(ready['result'] == 0 and ready['starts'] == 1 and ready['stops'] == 0 and ready['injected_stop_failures'] == 0, 'initial-ready-counters')
        require_live(ready, args.transport, 0); report['ready'] = ready
        previous_health = None; warm = None
        for cycle in range(1, args.cycles + 1):
            stage = 'cycle-restart' if cycle > 1 else 'initial-WebUI'
            if cycle > 1:
                started = guest.command('R', 'started')
                require(started['result'] == 0, 'real-restart-failed'); phase_counters(started, cycle)
                require_live(started, args.transport, 0)
            health, health_meta, peers, live = open_live_checks(guest, port, args.transport, context, expected_asset, previous_health, cycle)
            previous_health = health
            item = dict(cycle=cycle, health=health_meta, two_live_peers=live, gzip_asset_exact=True)
            report['cycles'].append(item); save()
            if cycle == 1:
                stage = 'injected-stop-failure'
                for peer in peers:
                    peer.require_open()
                failed = guest.command('F', 'stop-failed')
                require_injected_failure(live, failed, args.transport, cycle)
                item['injected_failure'] = dict(failed=failed, real_stop_count_unchanged=True)
                item['peer_endings'] = [peer.joined_after_server_stop() for peer in peers]
                item['peer_close_trigger'] = 'F-graceful-close-before-injected-SDK-failure'
                save(); require_healthy_endings(item['peer_endings']); peers = []
                duplicate = guest.command('R', 'started'); phase_counters(duplicate, cycle)
                require(duplicate['result'] == 259, 'duplicate-start-invalid-state-required')
                require(duplicate['live'] is True and duplicate['secure'] is (args.transport == 'wss')
                        and duplicate['async_requests'] == 0 and duplicate['allocation_failures'] == 0
                        and duplicate['tasks'] == failed['tasks'], 'duplicate-start-changed-retained-server')
                item['injected_failure']['duplicate_start'] = duplicate
            stage = 'real-SDK-stop'
            for peer in peers:
                peer.require_open()
            stop_started = time.monotonic(); stopped = guest.command('S', 'stopped')
            require_stopped(stopped, cycle)
            item['stopped'] = stopped; item['stop_command_host_seconds'] = round(time.monotonic() - stop_started, 3)
            if peers:
                item['peer_endings'] = [peer.joined_after_server_stop() for peer in peers]
                item['peer_close_trigger'] = 'S-graceful-close-before-real-SDK-stop'
                save(); require_healthy_endings(item['peer_endings'])
            peers = []; stage = 'TCP-and-idle-cleanup'
            quiet, cleanup = wait_quiescent(guest, stopped, cycle); item['quiescent'] = quiet; item['TCP_cleanup'] = cleanup
            released_tasks = live['tasks'] - quiet['tasks']
            expected_tasks = config['YORADIO_WEB_STATIC_WORKERS'] + 2  # HTTPD and reboot owner.
            require(type(expected_tasks) is int and released_tasks == expected_tasks, 'service-owned-task-release-delta')
            item['released_service_tasks'] = released_tasks
            measured = quiescent_tuple(quiet)
            if warm is None:
                warm = measured; item['memory_comparison'] = 'warm-baseline'
            else:
                require(measured == warm, 'repeated-quiescent-memory-or-task-drift'); item['memory_comparison'] = 'exact-warm-baseline-match'
            report['completed_cycles'] = cycle; save()
        guest.ensure_running(); checks_passed = True; report['state'] = 'CHECKS_PASSED_AWAITING_OWNED_PROCESS_JOIN'
    except BaseException as error:
        report.update(state='NONPASS', failure_stage=stage,
                      failure_category=str(error) if isinstance(error, CheckFailed) else type(error).__name__)
        if private is not None:
            with (private / 'failure.txt').open('x', encoding='utf-8') as failure:
                failure.write(traceback.format_exc())
    finally:
        if guest is not None:
            try:
                report['owned_process_cleanup'] = guest.stop_process()
                cleanup_ok = guest.joined and not guest.forced_kill
            except BaseException as error:
                cleanup_ok = False; report['cleanup_failure_category'] = type(error).__name__
            outstanding = peers + getattr(guest, 'partial_peers', [])
            if outstanding and guest.joined:
                for peer in outstanding:
                    try:
                        cleanup_ok = peer.emergency_cleanup() and cleanup_ok
                    except BaseException:
                        cleanup_ok = False
            elif outstanding:
                cleanup_ok = False
        else:
            cleanup_ok = False
        if log:
            log.close()
        if checks_passed and cleanup_ok:
            report.update(state='PASS', passed=True, stable_boot_identity=True, stable_quiescent_resources_after_warm_cycle=True,
                          successful_restarts=args.cycles - 1, real_successful_stops=args.cycles,
                          scope='Healthy server Close1001, real diagnostic SDK HTTPD joins/restarts; no physical timing claim')
        elif report['state'] != 'NONPASS':
            report.update(state='NONPASS', failure_stage='owned-cleanup', failure_category='owned-process-or-thread-cleanup-failed')
        save()
    print(json.dumps(dict(state=report['state'], passed=report['passed'], completed_cycles=report['completed_cycles'],
                          transport=args.transport, private_evidence_retained=private is not None)))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (CheckFailed, OSError, ValueError) as error:
        print(json.dumps(dict(state='REJECTED', passed=False, failure_category=str(error) if isinstance(error, CheckFailed) else type(error).__name__)))
        raise SystemExit(2)
