"""Pure driver controls: no SDK, QEMU, subprocesses, sockets or servers run."""
import contextlib
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import ssl
import socket
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name('run-cyd-httpd-lifecycle-qemu.py')
SPEC = importlib.util.spec_from_file_location('cyd_httpd_lifecycle_driver', SOURCE)
driver = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(driver)


def marker(**changes):
    value = dict(sequence=1, phase='snapshot', result=0, starts=1, stops=1,
                 injected_stop_failures=1, live=False, secure=False, clients=0,
                 sockets=0, tasks=14, async_requests=0, free_internal=188480,
                 largest_internal=112000, allocated_blocks=160, tcp_sample_ok=True,
                 tcp_active=0, tcp_timewait=0, allocation_failures=0, uptime_us=1000000)
    value.update(changes)
    return value


def config():
    return dict(IDF_TARGET='esp32', ETH_USE_OPENETH=True, FREERTOS_UNICORE=False,
                ESP_DEFAULT_CPU_FREQ_MHZ=240, YORADIO_NATIVE_AUDIO_OUTPUT_DAC=True,
                YORADIO_NATIVE_AUDIO_OUTPUT_PDM=False, YORADIO_NATIVE_AUDIO_OUTPUT_LEGACY_DAC=False,
                LWIP_TCP_MSL=60000, ESP_TASK_WDT_TIMEOUT_S=5, ESP_INT_WDT_TIMEOUT_MS=300,
                YORADIO_WEB_STATIC_WORKERS=2)


def health(**changes):
    value = dict(schema=1, cores=2, boot_id='0123456789abcdef', uptime_ms=1000,
                 heap=180000, largest=110000, minimum_heap=160000, tasks=18,
                 allocation_failures=0, decoder_failure={'sequence': 0},
                 stream_failure={'sequence': 0}, output={'failures': 0})
    value.update(changes)
    return value


def staged_files(build):
    build.mkdir(parents=True)
    files = {'0x1000': 'bootloader.bin', '0x8000': 'partition-table.bin',
             '0xe000': 'ota.bin', '0x10000': 'app.bin', '0x370000': 'spiffs.bin'}
    for name in files.values():
        (build / name).write_bytes(b'fixture-' + name.encode('ascii'))
    spec = dict(extra_esptool_args={'chip': 'esp32'}, flash_settings={'flash_size': '4MB'}, flash_files=files)
    (build / 'flasher_args.json').write_text(json.dumps(spec), encoding='utf-8')
    return spec


class PureControls(unittest.TestCase):
    def test_config_policy_and_bool_int_substitution(self):
        driver.validate_config(config())
        for key, wrong in [('ETH_USE_OPENETH', 1), ('FREERTOS_UNICORE', 0),
                           ('ESP_DEFAULT_CPU_FREQ_MHZ', True), ('LWIP_TCP_MSL', 1000),
                           ('YORADIO_NATIVE_AUDIO_OUTPUT_DAC', False)]:
            with self.subTest(key=key), self.assertRaises(driver.CheckFailed):
                driver.validate_config(dict(config(), **{key: wrong}))

    def test_marker_invalid_sample_fails_before_count_use(self):
        driver.validate_marker(marker())
        for changes in [dict(tcp_sample_ok=False), dict(tcp_sample_ok=1), dict(stops=True),
                        dict(result=False), dict(largest_internal=190000), dict(sequence=0),
                        dict(extra=0)]:
            with self.subTest(changes=changes), self.assertRaises(driver.CheckFailed):
                driver.validate_marker(marker(**changes))

    def test_sequence_duplicate_reset_and_skipped_records(self):
        sequence = driver.MarkerSequence()
        sequence.accept(marker(sequence=1))
        for value in [marker(sequence=1, uptime_us=1000001), marker(sequence=3, uptime_us=1000001),
                      marker(sequence=2, uptime_us=1000000)]:
            with self.subTest(value=value), self.assertRaises(driver.CheckFailed):
                sequence.accept(value)
        sequence.accept(marker(sequence=2, uptime_us=1000001))

    def test_guest_private_uart_parser_invalid_sample_and_fatal_gate(self):
        class Process:
            def poll(self): return None
        with tempfile.TemporaryDirectory(prefix='cyd-lifecycle-parser-') as temp:
            private = Path(temp); log = private / 'qemu.log'
            log.write_bytes(b'boot diagnostic\n' + driver.PREFIX.encode() + json.dumps(marker()).encode() + b'\n')
            guest = driver.Guest(Process(), private); guest.ensure_running()
            self.assertEqual(guest.events.popleft()['sequence'], 1)
            with log.open('ab') as stream:
                stream.write(driver.PREFIX.encode() + json.dumps(marker(sequence=2, uptime_us=1000001, tcp_sample_ok=False)).encode() + b'\n')
            with self.assertRaisesRegex(driver.CheckFailed, 'TCP-sample-invalid'):
                guest.ensure_running()
            self.assertEqual(guest.sequence.sequence, 1)
            log.write_bytes(b'Guru Meditation Error\n')
            with self.assertRaisesRegex(driver.CheckFailed, 'guest-fatal-diagnostic'):
                driver.Guest(Process(), private).ensure_running()

    def test_fresh_output_cannot_overwrite_or_escape_task_build(self):
        with tempfile.TemporaryDirectory(prefix='cyd-lifecycle-output-') as temp:
            root = Path(temp) / 'task'; (root / '.build').mkdir(parents=True)
            existing = root / '.build/existing'; existing.mkdir()
            with patch.object(driver, 'ROOT', root):
                self.assertEqual(driver.fresh_output(root / '.build/new'), root / '.build/new')
                for path in (existing, root / '.build', root / 'outside', root / '.build/../escape'):
                    with self.subTest(path=path), self.assertRaises(driver.CheckFailed):
                        driver.fresh_output(path)

    def test_injected_failure_is_exact_and_retains_real_owners(self):
        before = marker(stops=0, injected_stop_failures=0, live=True, clients=2, sockets=5, tasks=18)
        failed = dict(before, phase='stop-failed', result=-1, injected_stop_failures=1)
        driver.require_injected_failure(before, failed, 'ws', 1)
        for changes in [dict(result=-2), dict(result=0), dict(injected_stop_failures=0),
                        dict(injected_stop_failures=2), dict(stops=1), dict(starts=2),
                        dict(live=False), dict(clients=3), dict(sockets=6), dict(tasks=17),
                        dict(async_requests=1), dict(allocation_failures=1)]:
            with self.subTest(changes=changes), self.assertRaises(driver.CheckFailed):
                driver.require_injected_failure(before, dict(failed, **changes), 'ws', 1)
        driver.require_injected_failure(before, dict(failed, clients=0, sockets=3), 'ws', 1)

    def test_stopped_cannot_hide_retained_owners(self):
        driver.require_stopped(marker(), 1)
        for changes in [dict(result=-1), dict(stops=0), dict(secure=True), dict(live=True),
                        dict(clients=1), dict(sockets=1), dict(async_requests=1), dict(allocation_failures=1)]:
            with self.subTest(changes=changes), self.assertRaises(driver.CheckFailed):
                driver.require_stopped(marker(**changes), 1)

    def test_quiescence_waits_for_timewait_and_stable_idle_metrics(self):
        values = [marker(tcp_timewait=2), marker(free_internal=188400), marker(), marker(), marker()]
        class Guest:
            def command(self, command, phase, timeout):
                self.commands.append((command, phase, timeout))
                return values.pop(0)
            commands = []
        guest = Guest()
        with patch.object(driver.time, 'sleep'):
            quiet, result = driver.wait_quiescent(guest, marker(tcp_timewait=2), 1)
        self.assertEqual(quiet['free_internal'], 188480)
        self.assertEqual(len(guest.commands), 5)
        self.assertEqual(result['maximum_TCP_TIME_WAIT'], 2)
        self.assertEqual(result['stable_samples'], 3)
        self.assertEqual(result['host_timeout_seconds'], 150)

    def test_quiescence_rejects_even_first_invalid_tcp_sample(self):
        class Guest:
            def command(self, *args, **kwargs):
                raise AssertionError('must not poll after invalid initial sampler')
        with self.assertRaisesRegex(driver.CheckFailed, 'TCP-sample-invalid'):
            driver.wait_quiescent(Guest(), marker(tcp_sample_ok=False), 1)
        class InvalidGuest:
            def command(self, *args, **kwargs):
                return marker(tcp_sample_ok=False)
        with self.assertRaisesRegex(driver.CheckFailed, 'TCP-sample-invalid'):
            driver.wait_quiescent(InvalidGuest(), marker(), 1)

    def test_health_actual_schema_stable_identity_and_strict_types(self):
        driver.validate_health(health())
        driver.validate_health(health(uptime_ms=1001), health())
        for value in [health(schema=True), health(boot_id='short'), health(uptime_ms=True),
                      health(allocation_failures=1), health(output={'failures': False})]:
            with self.subTest(value=value), self.assertRaises(driver.CheckFailed):
                driver.validate_health(value)
        for value in [health(), health(uptime_ms=1001, boot_id='ffffffffffffffff')]:
            with self.subTest(value=value), self.assertRaises(driver.CheckFailed):
                driver.validate_health(value, health())

    def test_status_and_application_pong(self):
        value = dict(status=dict(audio=False, generation=3, station='fixture', title='test', format='MP3'),
                     payload=[dict(id='meta', value='test'), dict(id='fmt', value='MP3')])
        self.assertEqual(driver.valid_status(json.dumps(value)), 'status')
        self.assertEqual(driver.valid_status('{"pong":1}'), 'pong')
        value['payload'][0]['value'] = 'different'
        with self.assertRaises(driver.CheckFailed):
            driver.valid_status(json.dumps(value))
        with self.assertRaises(driver.CheckFailed):
            driver.valid_status('[]')
        with self.assertRaises(driver.CheckFailed):
            driver.decode_json('{"sequence":1,"sequence":2}')

    def test_healthy_requires_server_1001_exchange_and_clean_tls(self):
        frame = SimpleNamespace(code=1001)
        for secure in (False, True):
            ending = driver.classify_end(None, secure, frame, frame, True)
            self.assertTrue(ending['healthy'])
            driver.require_healthy_endings([ending, ending])
        cases = [(None, None, frame, True), (None, frame, None, True),
                 (None, SimpleNamespace(code=1000), frame, True), (None, frame, frame, False),
                 (ssl.SSLEOFError(), frame, frame, True), (ConnectionResetError(), frame, frame, True),
                 (TimeoutError(), frame, frame, True), (ValueError(), frame, frame, True)]
        for error, received, sent, server_first in cases:
            with self.subTest(error=error, received=received, sent=sent, server_first=server_first):
                ending = driver.classify_end(error, True, received, sent, server_first)
                self.assertFalse(ending['healthy'])
                self.assertEqual(ending['closure_category'], 'abnormal-fallback')
                with self.assertRaises(driver.CheckFailed):
                    driver.require_healthy_endings([ending, ending])
        self.assertEqual(driver.classify_end(ssl.SSLEOFError(), True, frame, frame, True)['TLS'],
                         'unclean-EOF-without-close-notify')

    def test_strict_tls_context_does_not_suppress_ragged_eof(self):
        context = driver.StrictEOFContext(ssl.PROTOCOL_TLS_CLIENT)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        with patch.object(ssl.SSLContext, 'wrap_socket', return_value='not-a-socket') as wrap:
            self.assertEqual(context.wrap_socket(object(), suppress_ragged_eofs=True), 'not-a-socket')
        self.assertFalse(wrap.call_args.kwargs['suppress_ragged_eofs'])
        now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        self.assertEqual(driver.certificate_window(now), (now - timedelta(minutes=5), now + timedelta(days=2)))

    def test_checked_flash_layout_is_erased_at_nvs(self):
        with tempfile.TemporaryDirectory(prefix='cyd-lifecycle-pure-') as temp:
            build = Path(temp) / 'build'; spec = staged_files(build)
            image, parts = driver.flash_parts(build)
            self.assertEqual(len(image), 4 * 1024 * 1024)
            self.assertEqual(image[0x9000:0xe000], b'\xff' * 0x5000)
            self.assertEqual(len(parts), 5)
            (build / 'partition-table.bin').write_bytes(b'x' * 4097)
            with self.assertRaises(driver.CheckFailed):
                driver.flash_parts(build)
            (build / 'partition-table.bin').write_bytes(b'x')
            spec['flash_files']['0x10000'] = '../outside.bin'
            (build.parent / 'outside.bin').write_bytes(b'x')
            (build / 'flasher_args.json').write_text(json.dumps(spec), encoding='utf-8')
            with self.assertRaises(driver.CheckFailed):
                driver.flash_parts(build)

    def test_public_report_excludes_private_material_and_paths(self):
        driver.public_guard(dict(failure_category='TimeoutError', state='NONPASS', sha256='a' * 64))
        for value in ['C:/private/evidence', 'C:\\private\\evidence', '/home/private/key',
                      '-----BEGIN PRIVATE KEY-----', 'https://secret@example.test']:
            with self.subTest(value=value), self.assertRaises(driver.CheckFailed):
                driver.public_guard(dict(nested=[value]))

    def test_owned_process_cleanup_joins_and_reports_forced_kill(self):
        class Process:
            def __init__(self, timeout=False):
                self.stdin = io.BytesIO(); self.returncode = None; self.timeout = timeout; self.killed = False
            def poll(self): return self.returncode
            def terminate(self): self.terminated = True
            def kill(self): self.killed = True
            def wait(self, timeout):
                if self.timeout and not self.killed:
                    raise subprocess.TimeoutExpired('synthetic-owned-process', timeout)
                self.returncode = -1
        for timeout in (False, True):
            process = Process(timeout)
            result = driver.Guest(process, Path('.')).stop_process()
            self.assertTrue(result['joined'])
            self.assertEqual(result['forced_kill'], timeout)
            self.assertTrue(process.stdin.closed)


class DriverTransactionControls(unittest.TestCase):
    """Run orchestration with synthetic objects; all OS process/network APIs mocked."""
    def run_scenario(self, root, *, forced_kill=False, drift=False, failed_result=-1, abnormal_close=False, retained_task=False):
        build = root / '.build/staged'; staged_files(build)
        (build / 'config').mkdir(); (build / 'config/sdkconfig.json').write_text(json.dumps(config()), encoding='utf-8')
        asset = root / 'yoRadio/data/www/script.js.gz'; asset.parent.mkdir(parents=True); asset.write_bytes(b'tracked-gzip-fixture')
        (build / 'fixture.json').write_text(json.dumps({'www/script.js.gz': driver.digest(asset)}), encoding='utf-8')
        qemu = root / 'synthetic-qemu'; qemu.write_bytes(b'no executable')
        rom = root / 'synthetic-rom'; rom.mkdir()
        private = root.parent / ('private-' + root.name); private.mkdir()
        events = []; guests = []
        class Guest:
            def __init__(self, process, private):
                self.cycle = 1; self.live = True; self.failures = 0; self.joined = False; self.forced_kill = forced_kill
                guests.append(self)
            def ensure_running(self): pass
            def wait_marker(self, phase, **kwargs):
                return marker(phase='ready', starts=1, stops=0, injected_stop_failures=0,
                              live=True, clients=0, sockets=3, tasks=18)
            def command(self, command, phase, **kwargs):
                events.append(command)
                if command == 'F':
                    self.failures = 1
                    return marker(phase=phase, result=failed_result, starts=1, stops=0,
                                  live=True, clients=0, sockets=3, tasks=18)
                if command == 'R':
                    if self.live:
                        return marker(phase=phase, result=259, starts=1, stops=0,
                                      live=True, clients=0, sockets=3, tasks=18)
                    self.live = True; self.cycle += 1
                    return marker(phase=phase, starts=self.cycle, stops=self.cycle - 1,
                                  live=True, sockets=3, tasks=18)
                if command == 'S':
                    self.live = False
                    return marker(phase=phase, starts=self.cycle, stops=self.cycle)
                raise AssertionError('unexpected synthetic command')
            def stop_process(self):
                events.append('guest-joined'); self.joined = True
                return dict(joined=True, forced_kill=forced_kill, exit_code=-1)
        class Peer:
            def require_open(self): pass
            def joined_after_server_stop(self):
                assert events[-1] in ('F', 'S', 'peer-server-EOF')
                events.append('peer-server-EOF')
                return dict(transport_end='EOF', TLS='not-used', healthy=not abnormal_close,
                            received_Close_code=None if abnormal_close else 1001,
                            sent_Close_code=None if abnormal_close else 1001, server_initiated=not abnormal_close,
                            host_close_called=False, reader_joined=True)
            def emergency_cleanup(self):
                assert guests[0].joined
                events.append('emergency-cleanup')
                return True
        def live_checks(guest, port, transport, context, expected_asset, previous, cycle):
            current = health(uptime_ms=1000 * cycle)
            return current, driver.validate_health(current, previous), [Peer(), Peer()], marker(
                starts=cycle, stops=cycle - 1, injected_stop_failures=0 if cycle == 1 else 1,
                live=True, clients=2, sockets=5, tasks=18)
        def quiet(guest, stopped, cycle):
            return marker(starts=cycle, stops=cycle, free_internal=188479 if drift and cycle == 2 else 188480,
                          tasks=15 if retained_task else 14), {}
        class Reservation:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def bind(self, address): assert address == ('127.0.0.1', 0)
            def getsockname(self): return ('127.0.0.1', 12345)
        output = root / '.build/report'
        with patch.object(driver, 'ROOT', root), patch.object(driver, 'QEMU_SHA256', driver.digest(qemu)), \
             patch.object(driver, 'private_directory', return_value=private), \
             patch.object(driver.subprocess, 'Popen', return_value=object()) as launch, \
             patch.object(driver.subprocess, 'run', side_effect=AssertionError('no subprocess helper allowed')), \
             patch.object(driver.socket, 'socket', return_value=Reservation()), \
             patch.object(driver, 'Guest', Guest), patch.object(driver, 'open_live_checks', side_effect=live_checks), \
             patch.object(driver, 'wait_quiescent', side_effect=quiet), contextlib.redirect_stdout(io.StringIO()):
            result = driver.main(['--build', str(build), '--qemu', str(qemu), '--rom', str(rom),
                                  '--output', str(output), '--transport', 'ws'])
        report = json.loads((output / 'report.json').read_text(encoding='utf-8'))
        command = launch.call_args.args[0]
        self.assertIn('user,model=open_eth,restrict=on,hostfwd=tcp:127.0.0.1:12345-:80', command)
        self.assertEqual(set(p.name for p in output.iterdir()), {'report.json', 'PRIVATE-LOCATION.json'})
        self.assertEqual(report['state'] == 'PASS', result == 0)
        return report, events

    def test_pass_requires_three_real_stops_two_restarts_and_owned_join(self):
        with tempfile.TemporaryDirectory(prefix='cyd-lifecycle-transaction-') as temp:
            report, events = self.run_scenario(Path(temp) / 'task')
        self.assertTrue(report['passed'])
        self.assertEqual(report['successful_restarts'], 2)
        self.assertEqual(report['real_successful_stops'], 3)
        self.assertEqual(events, ['F', 'peer-server-EOF', 'peer-server-EOF', 'R', 'S',
                                  'R', 'S', 'peer-server-EOF', 'peer-server-EOF',
                                  'R', 'S', 'peer-server-EOF', 'peer-server-EOF', 'guest-joined'])

    def test_nonpass_retained_for_forced_kill_drift_and_wrong_injected_error(self):
        for scenario in [dict(forced_kill=True), dict(drift=True), dict(failed_result=-2), dict(abnormal_close=True),
                         dict(retained_task=True)]:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(prefix='cyd-lifecycle-negative-') as temp:
                report, events = self.run_scenario(Path(temp) / 'task', **scenario)
                self.assertFalse(report['passed'])
                self.assertEqual(report['state'], 'NONPASS')
                self.assertIn('guest-joined', events)


if __name__ == '__main__':
    # A failing test may never launch a real process or open a network socket.
    with patch.object(subprocess, 'Popen', side_effect=AssertionError('real subprocess forbidden')), \
         patch.object(subprocess, 'run', side_effect=AssertionError('real subprocess helper forbidden')), \
         patch.object(socket, 'socket', side_effect=AssertionError('real network socket forbidden')):
        unittest.main()
