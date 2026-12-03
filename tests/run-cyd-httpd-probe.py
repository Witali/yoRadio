"""Compile the actual diagnostic TCP sampling functions under ASan/UBSan.

Deterministic queued-callback and RTOS-delay seams; no SDK or QEMU execution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / 'tests/target/cyd_httpd_lifecycle_qemu/lifecycle.c'
HARNESS = ROOT / 'tests/native/cyd_httpd_probe_test.c'
HELPER = ROOT / 'tools/codec_benchmark/run_output_dma_host.py'
sys.path.insert(0, str(HELPER.parent))
from run_output_dma_host import host, run


def identity(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    pins = {}
    for path in (Path(__file__), PROBE, HARNESS, HELPER):
        body = path.read_bytes()
        label = path.relative_to(ROOT).as_posix()
        destination = output / 'sources' / label
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(body)
        pins[label] = identity(body)
    source = (output / 'sources' / PROBE.relative_to(ROOT)).read_bytes()
    start = source.index(b'static struct tcpip_callback_msg *s_tcp_query;')
    end = source.index(b'esp_err_t __real_web_service_start', start)
    fragment = source[start:end]
    assert fragment.count(b'static void tcp_snapshot(') == 1
    assert fragment.count(b'static bool sample_tcp(') == 1
    (output / 'compiler.log').write_bytes(run(['gcc', '--version']))

    def execute(name, body, arguments=()):
        directory = output / name
        directory.mkdir()
        (directory / 'probe-production.inc').write_bytes(body)
        executable = directory / 'probe'
        command = ['gcc', '-std=c11', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                   '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                   '-fno-pie', '-no-pie', '-I' + host(directory),
                   host(output / 'sources' / HARNESS.relative_to(ROOT)), '-o', host(executable)]
        (directory / 'command.json').write_text(json.dumps(command, indent=2) + '\n')
        try:
            build_log = run(command)
        except subprocess.CalledProcessError as error:
            (directory / 'build.log').write_bytes(error.output)
            raise
        (directory / 'build.log').write_bytes(build_log)
        try:
            log = run(['env', 'ASAN_OPTIONS=detect_leaks=1:halt_on_error=1',
                       'UBSAN_OPTIONS=halt_on_error=1', 'timeout', '15', host(executable), *arguments])
            status = 0
        except subprocess.CalledProcessError as error:
            status, log = error.returncode, error.output
        (directory / 'test.log').write_bytes(log)
        assert b'AddressSanitizer' not in log and b'runtime error:' not in log, name
        return status, log

    status, log = execute('actual', fragment)
    assert status == 0 and b'PASS CYD TCP probe: 12 scenarios;' in log, (status, log)
    assert (output / 'actual/probe-production.inc').read_bytes() == fragment
    print(log.decode().strip(), flush=True)
    text = fragment.decode().replace('\r\n', '\n')
    controls = [
        ('ignore-inflight-claim',
         'if (!atomic_compare_exchange_strong(&s_tcp_query_inflight, &idle, true)) return false;',
         '(void)idle; atomic_store(&s_tcp_query_inflight, true);',
         'pending_query_cannot_reenqueue'),
        ('release-inflight-on-timeout',
         '    return atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight) &&',
         '    if (!atomic_load(&s_tcp_query_done)) atomic_store(&s_tcp_query_inflight, false);\n'
         '    return atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight) &&',
         'timeout_keeps_query_inflight'),
    ]
    rejected = {}
    for name, before, after, marker in controls:
        assert text.count(before) == 1, name
        mutated = text.replace(before, after).encode()
        status, log = execute(name, mutated, ['ownership'])
        assert status == 80 and ('SEMANTIC_FAILURE:' + marker + ':').encode() in log, (name, status, log)
        rejected[name] = {'compiled': True, 'detected': True, 'exit_status': status,
                          'expected_marker': marker, 'source_fragment': identity(mutated)}
        print('CONTROL ' + name + ': ' + marker, flush=True)
    report = {'schema': 'cyd-httpd-tcp-probe-host-v1', 'passed': True,
              'sanitizers': ['ASan', 'UBSan'], 'scenarios': 12, 'source_bindings': pins,
              'actual_fragment': identity(fragment), 'actual_fragment_matches_frozen_source': True,
              'negative_controls': rejected,
              'scope': 'Actual diagnostic TCP sampling declarations and functions, real C atomics, deterministic queued callback and converted-delay seams. No real lwIP/FreeRTOS scheduling, SDK, QEMU, socket or physical timing claim.'}
    (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
