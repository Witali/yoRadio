"""Prove CYD static async drain ownership across real HTTPD stop/restart in QEMU.

Requires the diagnostic lifecycle fixture plus /lifecycle-large.bin consisting
of bytes(range(256))*1024. Runs one active-static scenario and a normal restart
stop. All keys, flash, response bodies and raw logs stay in retained OS temp.
"""
import argparse
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time
import traceback

BASE_PATH = Path(__file__).with_name('run-cyd-httpd-lifecycle-qemu.py')
BASE_SHA256 = 'ce4050d29b211cffdb1d4299b16318a14cc606bb58b50d3c7a735b9c926a7dd0'
SPEC = importlib.util.spec_from_file_location('cyd_httpd_static_base', BASE_PATH)
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
ROOT = base.ROOT
QUIESCE_PREFIX = 'CYD_HTTPD_STATIC_QUIESCE '
OWNER_STACK_PREFIX = 'CYD_HTTPD_OWNER_STACK '
OWNER_STACK_BYTES = 6144
ASSET_NAME = 'www/lifecycle-large.bin'
ASSET_BYTES = bytes(range(256)) * 1024
ASSET_SHA256 = hashlib.sha256(ASSET_BYTES).hexdigest()
STATIC_TIMEOUT = 263
STATIC_WORKERS = 2
DRAIN_TIMEOUT = 30.0


def validate_quiesce(value):
    base.require(type(value) is dict and set(value) == {'entered_async', 'result', 'exit_async'}, 'static-quiesce-wrapper-schema')
    base.require(all(type(value[key]) is int for key in value), 'static-quiesce-wrapper-integer-types')
    base.require(value['entered_async'] >= 0 and value['exit_async'] >= 0, 'static-quiesce-wrapper-nonnegative-counts')
    return value


def quiesce_by_stop(private):
    """Bind each wrapper return to the next real command marker, never a P/R."""
    raw = (private / 'qemu.log').read_bytes()
    base.require(len(raw) <= 8 * 1024 * 1024, 'private-guest-log-limit')
    result = {}; pending = None; sequence = base.MarkerSequence()
    for raw_line in raw.split(b'\n')[:-1]:
        line = raw_line.decode('utf-8', errors='replace').strip()
        at = line.find(QUIESCE_PREFIX)
        if at >= 0:
            base.require(pending is None, 'duplicate-static-wrapper-before-command-return')
            pending = validate_quiesce(base.decode_json(line[at + len(QUIESCE_PREFIX):]))
        at = line.find(base.PREFIX)
        if at >= 0:
            marker = sequence.accept(base.decode_json(line[at + len(base.PREFIX):]))
            if pending is not None:
                base.require(marker['phase'] == 'stopped', 'static-wrapper-not-bound-to-stop-return')
                result[marker['sequence']] = pending; pending = None
    base.require(pending is None, 'static-wrapper-missing-command-return')
    return result


def validate_owner_stack(value):
    base.require(type(value) is dict and set(value) == {'phase', 'allocated_bytes', 'minimum_free_bytes'},
                 'owner-stack-sample-schema')
    base.require(type(value['phase']) is str and value['phase'] in ('before-start', 'after-start')
                 and type(value['allocated_bytes']) is int and type(value['minimum_free_bytes']) is int,
                 'owner-stack-sample-types-or-phase')
    base.require(value['allocated_bytes'] == OWNER_STACK_BYTES
                 and 0 < value['minimum_free_bytes'] <= value['allocated_bytes'], 'owner-stack-board-budget-or-free-sample')
    return value


def owner_stack_samples(private, restart_sequence):
    """Require one ordered pair immediately around this fixture's single R."""
    raw = (private / 'qemu.log').read_bytes()
    base.require(len(raw) <= 8 * 1024 * 1024, 'private-guest-log-limit')
    samples = []; bound = False; sequence = base.MarkerSequence()
    for raw_line in raw.split(b'\n')[:-1]:
        line = raw_line.decode('utf-8', errors='replace').strip()
        at = line.find(OWNER_STACK_PREFIX)
        if at >= 0:
            value = validate_owner_stack(base.decode_json(line[at + len(OWNER_STACK_PREFIX):]))
            base.require(len(samples) < 2, 'duplicate-owner-stack-samples')
            base.require(value['phase'] == ('before-start', 'after-start')[len(samples)], 'owner-stack-sample-order')
            samples.append(value)
        at = line.find(base.PREFIX)
        if at >= 0:
            marker = sequence.accept(base.decode_json(line[at + len(base.PREFIX):]))
            if samples and not bound:
                base.require(len(samples) == 2 and marker['phase'] == 'started'
                             and marker['sequence'] == restart_sequence and marker['result'] == 0,
                             'owner-stack-pair-not-bound-to-real-restart')
                bound = True
    base.require(len(samples) == 2 and bound, 'incomplete-owner-stack-restart-evidence')
    return samples


def require_static_result(evidence, marker, *, active):
    validate_quiesce(evidence)
    base.require(evidence['result'] == marker['result'] and evidence['result'] in (0, STATIC_TIMEOUT),
                 'stop-result-not-from-observed-static-drain')
    if active:
        base.require(evidence['entered_async'] > 0, 'static-drain-did-not-enter-with-async-owner')
    if evidence['result'] == 0:
        base.require(evidence['exit_async'] == 0, 'static-success-retained-async-owner')
    else:
        base.require(evidence['entered_async'] > 0 and evidence['exit_async'] > 0,
                     'static-timeout-without-retained-async-owner')


def require_retained(marker, active, transport):
    base.validate_marker(marker)
    base.phase_counters(marker, 1, failures=0)
    base.require(marker['result'] == STATIC_TIMEOUT and marker['live'] is True
                 and marker['secure'] is (transport == 'wss') and marker['tasks'] == active['tasks']
                 and marker['allocation_failures'] == 0, 'static-timeout-did-not-preserve-server-workers-credentials')


def wait_active_static(guest, transport):
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        marker = guest.command('P', 'snapshot')
        base.phase_counters(marker, 1, failures=0)
        base.require(marker['result'] == 0 and marker['live'] is True
                     and marker['secure'] is (transport == 'wss') and marker['allocation_failures'] == 0,
                     'static-probe-lost-live-server')
        if marker['async_requests'] > 0:
            base.require(marker['clients'] == 3, 'static-probe-needs-two-peers-and-one-HTTP-owner')
            return marker
        time.sleep(0.05)
    raise base.CheckFailed('stalled-static-async-owner-not-observed')


class SlowStatic:
    """Only the intentionally stalled actor may be drained after retained timeout."""
    def __init__(self, port, context):
        self.socket = None; self.closed = False; self.action = None
        raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            raw.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 512)
            self.receive_buffer = raw.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
            raw.settimeout(12); raw.connect(('127.0.0.1', port))
            self.socket = context.wrap_socket(raw, server_hostname='127.0.0.1') if context else raw
            self.socket.sendall(b'GET /lifecycle-large.bin HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\nAccept-Encoding: identity\r\n\r\n')
            # Do not read even headers here: keep the receive window bounded.
        except BaseException:
            if self.socket is not None:
                self.socket.close()
            else:
                raw.close()
            self.closed = True
            raise

    def drain_then_close(self, private, *, retained_timeout):
        base.require(not self.closed and self.action is None, 'stalled-actor-already-released')
        self.action = ('drain-then-close-only-stalled-actor-after-retained-static-timeout' if retained_timeout
                       else 'drain-then-close-stalled-actor-after-successful-SDK-join')
        metadata = dict(action=self.action, receive_buffer_before_connect=self.receive_buffer,
                        body_bytes=0, response_complete=False, body_exact=False)
        deadline = time.monotonic() + DRAIN_TIMEOUT; response = None; received = bytearray()
        try:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
            self.socket.settimeout(max(0.1, deadline - time.monotonic()))
            response = http.client.HTTPResponse(self.socket); response.begin()
            base.require(response.status == 200 and response.getheader('Content-Encoding') is None,
                         'large-static-response-status-or-encoding')
            base.require(response.chunked, 'large-static-production-chunked-response-required')
            metadata['HTTP_status'] = 200
            while True:
                remaining = deadline - time.monotonic()
                base.require(remaining > 0, 'stalled-static-drain-deadline')
                self.socket.settimeout(remaining)
                data = response.read1(8192)
                if not data:
                    metadata['response_complete'] = True
                    break
                received.extend(data)
                base.require(len(received) <= len(ASSET_BYTES), 'large-static-body-too-large')
            metadata['body_exact'] = bytes(received) == ASSET_BYTES
            base.require(not metadata['response_complete'] or metadata['body_exact'], 'complete-large-static-body-mismatch')
            metadata['response_end'] = 'complete'
        except (ssl.SSLError, OSError, http.client.HTTPException) as error:
            if isinstance(error, http.client.IncompleteRead):
                received.extend(error.partial)
            metadata['response_end'] = ('TLS-ragged-EOF' if isinstance(error, ssl.SSLEOFError)
                                        else 'receive-timeout' if isinstance(error, TimeoutError)
                                        else 'truncated-or-reset')
        except base.CheckFailed as error:
            if str(error) != 'stalled-static-drain-deadline':
                raise
            metadata['response_end'] = 'bounded-drain-deadline'
        finally:
            base.write_private(private / 'stalled-static-response-body.bin', received)
            metadata['body_bytes'] = len(received)
            if response is not None:
                response.close()
            self.socket.close(); self.closed = True
        base.require(metadata.get('HTTP_status') == 200 and received
                     and bytes(received) == ASSET_BYTES[:len(received)], 'large-static-body-prefix-not-proved')
        return metadata

    def emergency_cleanup(self):
        if not self.closed:
            self.socket.close(); self.closed = True


def peer_endings(peers):
    result = [peer.joined_after_server_stop() for peer in peers]
    return result


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    for name in ('build', 'qemu', 'rom', 'output'):
        result.add_argument('--' + name, type=Path, required=True)
    result.add_argument('--transport', choices=('ws', 'wss'), required=True)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    output = base.fresh_output(args.output); output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='cyd-httpd-static-quiesce-qemu-v1', state='PREPARING', passed=False,
                  transport=args.transport, physical_tested=False, injected_stop_failures=0,
                  private_location_pointer='PRIVATE-LOCATION.json',
                  fixture_scope='Diagnostic owner uses current board network-task budget6144B plus TCP callback; not production memory or physical timing measurements')
    private = None; guest = None; peers = []; actor = None; log = None; checks_passed = False
    stage = 'preparation'; cleanup_ok = False

    def save():
        base.public_guard(report)
        temporary = output / 'report.tmp'
        temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        temporary.replace(output / 'report.json')

    save()
    try:
        base.require(base.digest(BASE_PATH) == BASE_SHA256, 'reviewed-base-driver-pin-required')
        import websockets
        import websockets.sync.connection
        base.require(websockets.__version__ == base.WEBSOCKETS_VERSION
                     and base.digest(Path(websockets.sync.connection.__file__)) == base.WEBSOCKETS_SYNC_SHA256,
                     'reviewed-WebSocket-close-observer-version-required')
        build, qemu, rom = (path.resolve(strict=True) for path in (args.build, args.qemu, args.rom))
        base.require(build.is_relative_to(ROOT / '.build') and rom.is_dir(), 'staged-build-and-ROM-directory-required')
        base.require(base.digest(qemu) == base.QEMU_SHA256, 'fixed-QEMU-executable-pin')
        config = base.decode_json((build / 'config/sdkconfig.json').read_bytes()); base.validate_config(config)
        base.require(type(config.get('YORADIO_WEB_STATIC_WORKERS')) is int
                     and config['YORADIO_WEB_STATIC_WORKERS'] == STATIC_WORKERS, 'two-static-workers-required')
        asset = (ROOT / 'yoRadio/data/www/script.js.gz').read_bytes()
        inventory = base.decode_json((build / 'fixture.json').read_bytes())
        base.require(inventory.get('www/script.js.gz') == hashlib.sha256(asset).hexdigest(), 'staged-tracked-gzip-inventory')
        base.require(inventory.get(ASSET_NAME) == ASSET_SHA256
                     and (build / 'assets' / ASSET_NAME).read_bytes() == ASSET_BYTES, 'deterministic-large-static-fixture-required')
        flash, parts = base.flash_parts(build); private = base.private_directory()
        (output / 'PRIVATE-LOCATION.json').write_text(json.dumps(dict(PRIVATE_NOT_FOR_PUBLICATION=True,
            directory=str(private), contains='synthetic TLS keys, NVS, composed flash, raw UART and response body; exclude pointer and directory from publication'), indent=2) + '\n', encoding='utf-8')
        context = None
        if args.transport == 'wss':
            nvs, context, report['TLS_identity_metadata'] = base.fresh_tls(private); flash[0x9000:0xe000] = nvs
        base.write_private(private / 'flash.bin', flash)
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
        command = [str(qemu), '-no-user-config', '-global', 'driver=ssi.esp32.spi,property=input-delay-ns,value=25',
                   '-audiodev', 'none,id=quiet', '-M', 'esp32,st7789=on,audiodev=quiet,dac-rate=48000', '-smp', '2',
                   '-L', str(rom), '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-no-reboot', '-snapshot',
                   '-nic', f'user,model=open_eth,restrict=on,hostfwd=tcp:127.0.0.1:{port}-:{443 if context else 80}',
                   '-drive', 'file=' + str(private / 'flash.bin').replace(',', ',,') + ',if=mtd,format=raw']
        report.update(state='RUNNING', source_runner_sha256=base.digest(Path(__file__)), base_driver_sha256=BASE_SHA256,
                      qemu_sha256=base.QEMU_SHA256, diagnostic_config_sha256=base.digest(build / 'config/sdkconfig.json'),
                      input_flash_parts=parts, large_public_asset=dict(bytes=len(ASSET_BYTES), sha256=ASSET_SHA256),
                      unchanged_MSL_ms=60000, loopback_only=True, restricted_OpenETH=True,
                      TLS_scope='Server close_notify EOF; reciprocal TLS shutdown and FIN/ACK not observed')
        log = (private / 'qemu.log').open('xb')
        process = subprocess.Popen(command, cwd=private, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        guest = base.Guest(process, private); stage = 'initial-ready'; save()
        ready = guest.wait_marker('ready', timeout=base.BOOT_TIMEOUT)
        base.phase_counters(ready, 1, failures=0); base.require(ready['result'] == 0, 'initial-ready-result')
        base.require_live(ready, args.transport, 0); report['ready'] = ready
        first_health, first_meta, peers, live = base.open_live_checks(guest, port, args.transport, context, asset, None, 1, failures=0)
        report['initial_health'] = first_meta; report['two_live_peers'] = live
        for peer in peers:
            peer.require_open()
        stage = 'stalled-static-admission'; actor = SlowStatic(port, context)
        active = wait_active_static(guest, args.transport); report['active_static'] = active
        for peer in peers:
            peer.require_open()
        stage = 'active-static-stop'; started = time.monotonic(); stopped = guest.command('S', 'stopped')
        report['first_stop'] = stopped; report['first_stop_command_host_seconds'] = round(time.monotonic() - started, 3)
        evidence = quiesce_by_stop(private)
        base.require(stopped['sequence'] in evidence, 'stop-did-not-reach-observed-static-quiesce')
        first_wrapper = evidence[stopped['sequence']]; require_static_result(first_wrapper, stopped, active=True)
        report['first_static_quiesce'] = first_wrapper
        retained = stopped['result'] == STATIC_TIMEOUT
        if retained:
            require_retained(stopped, active, args.transport)
        else:
            base.require_stopped(stopped, 1, failures=0)
        report['initial_peer_endings'] = peer_endings(peers); save()
        base.require_healthy_endings(report['initial_peer_endings']); peers = []
        stage = 'release-only-stalled-static-actor'
        report['stalled_actor_release'] = actor.drain_then_close(private, retained_timeout=retained)
        stop_markers = [stopped]
        if retained:
            stage = 'static-stop-retry'; stopped = guest.command('S', 'stopped'); stop_markers.append(stopped)
            base.require_stopped(stopped, 1, failures=0); report['retry_stop'] = stopped
        stage = 'first-TCP-and-idle-cleanup'
        quiet, cleanup = base.wait_quiescent(guest, stopped, 1, failures=0)
        base.require(live['tasks'] - quiet['tasks'] == STATIC_WORKERS + 2, 'joined-service-task-owners-not-released')
        report['first_quiescent'] = quiet; report['first_TCP_cleanup'] = cleanup; save()
        stage = 'real-restart'; restarted = guest.command('R', 'started')
        base.phase_counters(restarted, 2, failures=0); base.require(restarted['result'] == 0, 'real-restart-failed')
        base.require_live(restarted, args.transport, 0); report['restart'] = restarted
        _, second_meta, peers, second_live = base.open_live_checks(guest, port, args.transport, context, asset, first_health, 2, failures=0)
        report['restarted_health'] = second_meta; report['restarted_two_live_peers'] = second_live
        for peer in peers:
            peer.require_open()
        stage = 'final-normal-stop'; final = guest.command('S', 'stopped'); stop_markers.append(final)
        base.require_stopped(final, 2, failures=0); report['final_stop'] = final
        report['final_peer_endings'] = peer_endings(peers); save()
        base.require_healthy_endings(report['final_peer_endings']); peers = []
        stage = 'final-TCP-and-idle-cleanup'
        final_quiet, final_cleanup = base.wait_quiescent(guest, final, 2, failures=0)
        base.require(second_live['tasks'] - final_quiet['tasks'] == STATIC_WORKERS + 2, 'restarted-service-task-owners-not-released')
        base.require(base.quiescent_tuple(quiet) == base.quiescent_tuple(final_quiet), 'repeated-quiescent-memory-or-task-drift')
        report['final_quiescent'] = final_quiet; report['final_TCP_cleanup'] = final_cleanup
        all_evidence = quiesce_by_stop(private)
        base.require(set(all_evidence) == {value['sequence'] for value in stop_markers}, 'static-wrapper-stop-correspondence')
        for index, value in enumerate(stop_markers):
            require_static_result(all_evidence[value['sequence']], value, active=index == 0)
        report['static_quiesce_returns'] = [dict(stop_sequence=value['sequence'], **all_evidence[value['sequence']]) for value in stop_markers]
        report['owner_stack_samples'] = owner_stack_samples(private, restarted['sequence'])
        report['owner_stack_scope'] = ('Diagnostic owner before/after this restart, board network-task allocation6144B; '
                                       'observed minimum free bytes, no physical or worst-case stack guarantee')
        guest.ensure_running(); checks_passed = True; report['state'] = 'CHECKS_PASSED_AWAITING_OWNED_PROCESS_JOIN'
    except BaseException as error:
        report.update(state='NONPASS', failure_stage=stage,
                      failure_category=str(error) if isinstance(error, base.CheckFailed) else type(error).__name__)
        if private is not None:
            with (private / 'failure.txt').open('x', encoding='utf-8') as failure:
                failure.write(traceback.format_exc())
    finally:
        if guest is not None:
            try:
                report['owned_process_cleanup'] = guest.stop_process(); cleanup_ok = guest.joined and not guest.forced_kill
            except BaseException as error:
                report['cleanup_failure_category'] = type(error).__name__
            if guest.joined:
                if actor is not None:
                    try:
                        actor.emergency_cleanup()
                    except BaseException:
                        cleanup_ok = False
                for peer in peers + getattr(guest, 'partial_peers', []):
                    try:
                        cleanup_ok = peer.emergency_cleanup() and cleanup_ok
                    except BaseException:
                        cleanup_ok = False
            else:
                cleanup_ok = False
        if log is not None:
            log.close()
        if checks_passed and cleanup_ok:
            report.update(state='PASS', passed=True, real_successful_stops=2, successful_restarts=1,
                          active_static_ownership_proved=True, stable_quiescent_resources=True)
        elif report['state'] != 'NONPASS':
            report.update(state='NONPASS', failure_stage='owned-cleanup', failure_category='owned-process-or-thread-cleanup-failed')
        save()
    print(json.dumps(dict(state=report['state'], passed=report['passed'], transport=args.transport,
                          private_evidence_retained=private is not None)))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (base.CheckFailed, OSError, ValueError) as error:
        print(json.dumps(dict(state='REJECTED', passed=False,
                             failure_category=str(error) if isinstance(error, base.CheckFailed) else type(error).__name__)))
        raise SystemExit(2)
