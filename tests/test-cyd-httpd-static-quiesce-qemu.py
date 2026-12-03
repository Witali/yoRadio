"""Process/network-free controls for the active-static companion driver."""
import contextlib
import importlib.util
import io
import http.client
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name('run-cyd-httpd-static-quiesce-qemu.py')
SPEC = importlib.util.spec_from_file_location('cyd_static_driver', SOURCE)
driver = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(driver)
FIXTURES = importlib.util.spec_from_file_location('cyd_lifecycle_pure_fixtures', SOURCE.with_name('test-cyd-httpd-lifecycle-qemu.py'))
fixtures = importlib.util.module_from_spec(FIXTURES); FIXTURES.loader.exec_module(fixtures)
base = driver.base


class OwnershipControls(unittest.TestCase):
    def test_owner_stack_schema_budget_and_nonzero_free(self):
        value = dict(phase='before-start', allocated_bytes=6144, minimum_free_bytes=2048)
        self.assertEqual(driver.validate_owner_stack(value), value)
        for changes in [dict(phase='unexpected'), dict(phase=True), dict(allocated_bytes=4096),
                        dict(allocated_bytes=True), dict(minimum_free_bytes=True),
                        dict(minimum_free_bytes=0), dict(minimum_free_bytes=-1),
                        dict(minimum_free_bytes=6145), dict(extra=0)]:
            with self.subTest(changes=changes), self.assertRaises(base.CheckFailed):
                driver.validate_owner_stack(dict(value, **changes))

    def test_owner_stack_pair_order_duplicates_and_restart_binding(self):
        before = driver.OWNER_STACK_PREFIX + json.dumps(dict(phase='before-start', allocated_bytes=6144, minimum_free_bytes=2048)) + '\n'
        after = driver.OWNER_STACK_PREFIX + json.dumps(dict(phase='after-start', allocated_bytes=6144, minimum_free_bytes=1024)) + '\n'
        initial = base.PREFIX + json.dumps(fixtures.marker(sequence=1, phase='ready')) + '\n'
        started = base.PREFIX + json.dumps(fixtures.marker(sequence=2, phase='started', uptime_us=1000001)) + '\n'
        with tempfile.TemporaryDirectory(prefix='cyd-owner-stack-pure-') as temp:
            private = Path(temp); log = private / 'qemu.log'
            log.write_text(initial + before + after + started, encoding='utf-8')
            samples = driver.owner_stack_samples(private, 2)
            self.assertEqual([value['phase'] for value in samples], ['before-start', 'after-start'])
            for body in [initial + started, initial + before, initial + before + started,
                         initial + after + before + started, initial + before + before + after + started,
                         initial + before + after + started + after,
                         initial + before + after + started.replace('"started"', '"snapshot"'),
                         initial + before + after + started.replace('"result": 0', '"result": 263'),
                         initial + driver.OWNER_STACK_PREFIX + '{bad-json}\n']:
                log.write_text(body, encoding='utf-8')
                with self.subTest(body=body), self.assertRaises((base.CheckFailed, json.JSONDecodeError)):
                    driver.owner_stack_samples(private, 2)
            log.write_text(initial + before + after + started, encoding='utf-8')
            with self.assertRaises(base.CheckFailed):
                driver.owner_stack_samples(private, 3)

    def test_wrapper_schema_rejects_bool_unknown_and_negative_counts(self):
        driver.validate_quiesce(dict(entered_async=1, result=263, exit_async=1))
        for value in [dict(entered_async=True, result=263, exit_async=1),
                      dict(entered_async=1, result=0, exit_async=-1),
                      dict(entered_async=1, result=0, exit_async=0, extra=0)]:
            with self.subTest(value=value), self.assertRaises(base.CheckFailed):
                driver.validate_quiesce(value)

    def test_static_entry_success_and_retained_timeout_proofs(self):
        driver.require_static_result(dict(entered_async=1, result=0, exit_async=0), fixtures.marker(), active=True)
        driver.require_static_result(dict(entered_async=1, result=263, exit_async=1), fixtures.marker(result=263), active=True)
        for evidence, result in [(dict(entered_async=0, result=0, exit_async=0), 0),
                                 (dict(entered_async=1, result=0, exit_async=1), 0),
                                 (dict(entered_async=1, result=263, exit_async=0), 263),
                                 (dict(entered_async=1, result=0, exit_async=0), 263)]:
            with self.subTest(evidence=evidence, result=result), self.assertRaises(base.CheckFailed):
                driver.require_static_result(evidence, fixtures.marker(result=result), active=True)

    def test_retained_timeout_requires_zero_injection_and_all_server_tasks(self):
        active = fixtures.marker(tasks=18)
        value = fixtures.marker(result=263, starts=1, stops=0, injected_stop_failures=0,
                                live=True, clients=1, sockets=4, tasks=18, async_requests=1)
        driver.require_retained(value, active, 'ws')
        for changes in [dict(tasks=17), dict(live=False), dict(stops=1), dict(injected_stop_failures=1),
                        dict(result=0), dict(allocation_failures=1)]:
            with self.subTest(changes=changes), self.assertRaises(base.CheckFailed):
                driver.require_retained(dict(value, **changes), active, 'ws')

    def test_wrapper_log_is_bound_to_exact_next_stop(self):
        with tempfile.TemporaryDirectory(prefix='cyd-static-parser-') as temp:
            private = Path(temp)
            first = fixtures.marker(sequence=1, injected_stop_failures=0)
            second = fixtures.marker(sequence=2, uptime_us=1000001, phase='stopped', injected_stop_failures=0)
            wrapper = dict(entered_async=1, result=0, exit_async=0)
            prefix = base.PREFIX + json.dumps(first) + '\n' + driver.QUIESCE_PREFIX + json.dumps(wrapper) + '\n'
            (private / 'qemu.log').write_text(prefix + base.PREFIX + json.dumps(second) + '\n', encoding='utf-8')
            self.assertEqual(driver.quiesce_by_stop(private), {2: wrapper})
            for suffix in [base.PREFIX + json.dumps(dict(second, phase='snapshot')) + '\n',
                           driver.QUIESCE_PREFIX + json.dumps(wrapper) + '\n', '']:
                (private / 'qemu.log').write_text(prefix + suffix, encoding='utf-8')
                with self.subTest(suffix=suffix), self.assertRaises(base.CheckFailed):
                    driver.quiesce_by_stop(private)


class SlowActorControls(unittest.TestCase):
    class Socket:
        def __init__(self): self.events = []
        def setsockopt(self, level, option, value): self.events.append(('option', option, value))
        def getsockopt(self, level, option): return 512
        def settimeout(self, value): self.events.append(('timeout', value))
        def connect(self, address): self.events.append(('connect', address))
        def sendall(self, data): self.events.append(('send', data))
        def close(self): self.events.append(('closed',))

    def test_receive_buffer_set_before_connect_and_no_initial_body_reads(self):
        raw = self.Socket()
        with patch.object(socket, 'socket', return_value=raw):
            actor = driver.SlowStatic(12345, None)
        self.assertEqual(raw.events[0], ('option', socket.SO_RCVBUF, 512))
        self.assertEqual(raw.events[2], ('connect', ('127.0.0.1', 12345)))
        self.assertTrue(raw.events[3][1].startswith(b'GET /lifecycle-large.bin HTTP/1.1\r\n'))
        self.assertFalse(actor.closed)

    def drain(self, *, truncated=False, bad_status=False):
        raw = self.Socket(); actor = driver.SlowStatic.__new__(driver.SlowStatic)
        actor.socket = raw; actor.closed = False; actor.action = None; actor.receive_buffer = 512
        class Response:
            status = 404 if bad_status else 200
            chunked = True
            def __init__(self, sock): self.position = 0
            def begin(self): pass
            def getheader(self, name): return None
            def close(self): pass
            def read1(self, count):
                if truncated and self.position:
                    raise http.client.IncompleteRead(b'')
                data = driver.ASSET_BYTES[self.position:self.position + (512 if truncated else count)]
                self.position += len(data)
                return data
        with tempfile.TemporaryDirectory(prefix='cyd-static-body-pure-') as temp:
            private = Path(temp)
            with patch.object(http.client, 'HTTPResponse', Response):
                if bad_status:
                    with self.assertRaises(base.CheckFailed):
                        actor.drain_then_close(private, retained_timeout=True)
                    result = None
                else:
                    result = actor.drain_then_close(private, retained_timeout=True)
                    saved = (private / 'stalled-static-response-body.bin').read_bytes()
                    self.assertEqual(saved, driver.ASSET_BYTES[:len(saved)])
        self.assertTrue(actor.closed)
        self.assertEqual(raw.events[-1], ('closed',))
        return result

    def test_drain_proves_complete_exact_public_body(self):
        result = self.drain()
        self.assertTrue(result['response_complete'])
        self.assertTrue(result['body_exact'])
        self.assertEqual(result['body_bytes'], 262144)

    def test_drain_retains_truthful_partial_body_and_rejects_404(self):
        result = self.drain(truncated=True)
        self.assertFalse(result['response_complete'])
        self.assertFalse(result['body_exact'])
        self.assertEqual(result['body_bytes'], 512)
        self.assertEqual(result['response_end'], 'truncated-or-reset')
        self.drain(bad_status=True)


class ScenarioControls(unittest.TestCase):
    def scenario(self, root, *, retained=False, early_timeout=False, drift=False, forced_kill=False, unhealthy=False, missing_stack=False):
        build = root / '.build/staged'; fixtures.staged_files(build)
        (build / 'config').mkdir()
        config = dict(fixtures.config(), YORADIO_WEB_STATIC_WORKERS=2)
        (build / 'config/sdkconfig.json').write_text(json.dumps(config), encoding='utf-8')
        asset = root / 'yoRadio/data/www/script.js.gz'; asset.parent.mkdir(parents=True); asset.write_bytes(b'gzip-public-fixture')
        large = build / 'assets' / driver.ASSET_NAME; large.parent.mkdir(parents=True); large.write_bytes(driver.ASSET_BYTES)
        (build / 'fixture.json').write_text(json.dumps({'www/script.js.gz': base.digest(asset), driver.ASSET_NAME: driver.ASSET_SHA256}), encoding='utf-8')
        qemu = root / 'not-an-executable'; qemu.write_bytes(b'synthetic-QEMU-only')
        rom = root / 'rom'; rom.mkdir(); private = root.parent / ('private-' + root.name); private.mkdir()
        events = []; guests = []
        class Guest:
            def __init__(self, process, location):
                self.private = location; self.starts = 1; self.stops = 0; self.sequence = 0; self.stop_commands = 0
                self.joined = False; self.forced_kill = forced_kill; guests.append(self)
            def emit(self, phase, *, result=0, active=False, stopped=False):
                self.sequence += 1
                value = fixtures.marker(sequence=self.sequence, uptime_us=self.sequence * 1000000,
                    phase=phase, result=result, starts=self.starts, stops=self.stops, injected_stop_failures=0,
                    live=not stopped, clients=0 if stopped or phase in ('ready', 'started') else 3 if active else 2,
                    sockets=0 if stopped else 6 if active else 5, tasks=14 if stopped else 18,
                    async_requests=1 if active else 0)
                with (self.private / 'qemu.log').open('a', encoding='utf-8') as stream:
                    stream.write(base.PREFIX + json.dumps(value) + '\n')
                return value
            def wait_marker(self, phase, **kwargs): return self.emit('ready')
            def command(self, command, phase, **kwargs):
                events.append(command)
                if command == 'P': return self.emit('snapshot', active=True)
                if command == 'S':
                    self.stop_commands += 1; initial_timeout = self.stop_commands == 1 and (retained or early_timeout)
                    if not (early_timeout and self.stop_commands == 1):
                        wrapper = dict(entered_async=1 if self.stop_commands == 1 else 0,
                                       result=263 if initial_timeout else 0, exit_async=1 if initial_timeout else 0)
                        with (self.private / 'qemu.log').open('a', encoding='utf-8') as stream:
                            stream.write(driver.QUIESCE_PREFIX + json.dumps(wrapper) + '\n')
                    if initial_timeout:
                        return self.emit('stopped', result=263, active=True)
                    self.stops += 1
                    return self.emit('stopped', stopped=True)
                if command == 'R':
                    assert self.stops == 1
                    if not missing_stack:
                        with (self.private / 'qemu.log').open('a', encoding='utf-8') as stream:
                            for phase, free in [('before-start', 2048), ('after-start', 1024)]:
                                stream.write(driver.OWNER_STACK_PREFIX + json.dumps(dict(phase=phase, allocated_bytes=6144, minimum_free_bytes=free)) + '\n')
                    self.starts += 1
                    return self.emit('started')
                raise AssertionError('no F or unknown command allowed')
            def ensure_running(self): pass
            def stop_process(self):
                events.append('guest-joined'); self.joined = True
                return dict(joined=True, forced_kill=forced_kill, exit_code=-1)
        class Peer:
            def require_open(self): pass
            def joined_after_server_stop(self):
                assert events[-1] in ('S', 'peer-1001')
                events.append('peer-1001')
                return dict(healthy=not unhealthy, received_Close_code=1001, sent_Close_code=1001,
                            server_initiated=True, transport_end='EOF', TLS='not-used', host_close_called=False)
            def emergency_cleanup(self):
                assert guests[0].joined
                events.append('peer-emergency-after-guest'); return True
        class Actor:
            def __init__(self, port, context): events.append('actor-stalled')
            def drain_then_close(self, location, *, retained_timeout):
                assert retained_timeout == retained
                assert guests[0].stops == (0 if retained else 1)
                events.append('actor-release-retained' if retained_timeout else 'actor-release-after-join')
                return dict(response_complete=False, body_exact=False, body_bytes=512)
            def emergency_cleanup(self):
                assert guests[0].joined
                events.append('actor-emergency-after-guest')
        class Reservation:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def bind(self, address): assert address == ('127.0.0.1', 0)
            def getsockname(self): return ('127.0.0.1', 12345)
        def live_checks(guest, port, transport, context, asset, previous, cycle, *, failures):
            assert failures == 0
            current = fixtures.health(uptime_ms=1000 * cycle)
            return current, base.validate_health(current, previous), [Peer(), Peer()], guest.emit('snapshot')
        def quiet(guest, stopped, cycle, *, failures):
            assert failures == 0
            base.require_stopped(stopped, cycle, failures=0)
            return dict(stopped, free_internal=188479 if drift and cycle == 2 else 188480), {}
        output = root / '.build/result'
        with patch.object(driver, 'ROOT', root), patch.object(base, 'ROOT', root), \
             patch.object(driver, 'BASE_SHA256', base.digest(driver.BASE_PATH)), \
             patch.object(base, 'QEMU_SHA256', base.digest(qemu)), \
             patch.object(base, 'private_directory', return_value=private), \
             patch.object(subprocess, 'Popen', return_value=object()), \
             patch.object(socket, 'socket', return_value=Reservation()), \
             patch.object(base, 'Guest', Guest), patch.object(driver, 'SlowStatic', Actor), \
             patch.object(base, 'open_live_checks', side_effect=live_checks), \
             patch.object(base, 'wait_quiescent', side_effect=quiet), contextlib.redirect_stdout(io.StringIO()):
            result = driver.main(['--build', str(build), '--qemu', str(qemu), '--rom', str(rom),
                                  '--output', str(output), '--transport', 'ws'])
        report = json.loads((output / 'report.json').read_text(encoding='utf-8'))
        self.assertEqual(result == 0, report['passed'])
        self.assertNotIn('F', events)
        return report, events

    def test_successful_initial_drain_and_normal_restart(self):
        with tempfile.TemporaryDirectory(prefix='cyd-static-scenario-') as temp:
            report, events = self.scenario(Path(temp) / 'task')
        self.assertTrue(report['passed'])
        self.assertEqual(report['real_successful_stops'], 2)
        self.assertEqual(report['successful_restarts'], 1)
        self.assertEqual(len(report['static_quiesce_returns']), 2)
        self.assertEqual([value['phase'] for value in report['owner_stack_samples']], ['before-start', 'after-start'])
        self.assertTrue(all(value['allocated_bytes'] == 6144 for value in report['owner_stack_samples']))
        self.assertEqual(events[:6], ['actor-stalled', 'P', 'S', 'peer-1001', 'peer-1001', 'actor-release-after-join'])

    def test_retained_static_timeout_releases_only_actor_then_retries(self):
        with tempfile.TemporaryDirectory(prefix='cyd-static-retained-') as temp:
            report, events = self.scenario(Path(temp) / 'task', retained=True)
        self.assertTrue(report['passed'])
        self.assertEqual(report['first_stop']['stops'], 0)
        self.assertEqual(report['first_static_quiesce'], dict(entered_async=1, result=263, exit_async=1))
        self.assertEqual(len(report['static_quiesce_returns']), 3)
        self.assertEqual(events[:7], ['actor-stalled', 'P', 'S', 'peer-1001', 'peer-1001', 'actor-release-retained', 'S'])

    def test_early_ws_timeout_cannot_be_reclassified_as_static(self):
        with tempfile.TemporaryDirectory(prefix='cyd-static-early-timeout-') as temp:
            report, events = self.scenario(Path(temp) / 'task', early_timeout=True)
        self.assertFalse(report['passed'])
        self.assertEqual(report['failure_category'], 'stop-did-not-reach-observed-static-quiesce')
        self.assertNotIn('actor-release-retained', events)
        self.assertLess(events.index('guest-joined'), events.index('actor-emergency-after-guest'))

    def test_unhealthy_peer_drift_and_forced_cleanup_cannot_pass(self):
        for scenario in [dict(unhealthy=True), dict(drift=True), dict(forced_kill=True), dict(missing_stack=True)]:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(prefix='cyd-static-negative-') as temp:
                report, events = self.scenario(Path(temp) / 'task', **scenario)
                self.assertFalse(report['passed'])
                self.assertEqual(report['state'], 'NONPASS')
                self.assertIn('guest-joined', events)


if __name__ == '__main__':
    with patch.object(subprocess, 'Popen', side_effect=AssertionError('real process forbidden')), \
         patch.object(subprocess, 'run', side_effect=AssertionError('real subprocess helper forbidden')), \
         patch.object(socket, 'socket', side_effect=AssertionError('real socket forbidden')):
        unittest.main()
