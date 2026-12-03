# CYD full HTTPD stop/restart — QEMU, 2026-12-03

**PASS for the four defined runtime cases**, plus host/compiler regressions.
No physical board was used. See [summary](summary.json),
[source bindings](source-bindings.json), and [original/projection hashes](projections.json).
The campaign date is an identifier; collection UTC is recorded separately.

The change adds the trusted internal `web_service_stop()` API. It gates upload,
OTA, Wi-Fi provisioning and WS application work, gracefully closes WS peers, drains async static owners, joins
SDK HTTPD, then releases transport/workers. Failed cleanup retains ownership
for retry. Boot identity remains stable on restart. The public audio Stop
route is unchanged. [Lifecycle contract](../../../docs/CYD_HTTPD_LIFECYCLE.md).

## Runtime results

| Case | SDK joins | Restarts | Warm free internal B | Largest block B | Allocated blocks | Tasks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| normal-ws | 3 | 2 | 188864 | 110592 | 195 | 14 |
| normal-wss | 3 | 2 | 187440 | 110592 | 205 | 14 |
| static-ws | 2 | 1 | 188848 | 110592 | 195 | 14 |
| static-wss | 2 | 1 | 185392 | 110592 | 205 | 14 |

Each normal case has two live peers, status and application ping/pong, exact
13588-byte tracked gzip WebUI delivery, three successful SDK joins and two
real restarts. An injected first `httpd_stop` failure must retain the server,
reject duplicate start, and permit a successful stop retry. The wrapper injects
`ESP_FAIL` before the SDK call; successful stop counts increment only after
the real SDK returns. Peers exchange server-initiated Close **1001**, with
joined host reader threads and no host-initiated close used to create success.

The static cases additionally hold a real async request for the deterministic
262144-byte `lifecycle-large.bin` while both WS peers remain live. The actual
`web_static_quiesce()` wrapper must show async ownership at entry. Both cases
observe `ESP_ERR_TIMEOUT` with ownership/server/tasks retained. Only afterward
the stalled actor drains the complete exact file; retry then joins HTTPD.
The restarted WebUI/status/pong works, followed by another real stop.

Stop requires zero sockets, clients and async requests, four released tasks
(HTTPD, two static workers, idle reboot worker), and zero allocation failures.
Cleanup also waits for actual TCP active/TIME_WAIT lists to empty and three
stable resource samples. TCP MSL remains **60000 ms**, so normal TIME_WAIT
cleanup takes about 120 seconds. Every case has exact repeated **warm** equality
of free internal heap, largest block, allocated-block count and task count.
This is finite-workload evidence, not proof against every possible leak.

## Retained failures and diagnostic corrections

- [Initial WS pilot](retained-attempts/pre-graceful-ws-pilot.json) joined the
  server but peers saw 1006. It is a historical smoke result, not normal-close
  acceptance. The production fix now performs an HTTPD-owned Close1001 sweep,
  permits a current frame/Close reply to finish, and gates new application work.
- [WSS01](retained-attempts/wss-final-01.json) and
  [WSS02](retained-attempts/wss-final-02.json) remain NONPASS before initial
  WebUI completion. [Same-identity image controls](tls-controls/tls-image-control-01-report.json)
  observed a native TLS-open timeout at 3057145 us against the unchanged
  3000000-us budget. After lowering only diagnostic UART polling frequency
  from 10 to 50 ms, [both control images passed health](tls-controls/tls-image-control-02-report.json).
  Host conditions also changed; this does not isolate observer cost from host
  load. No production TLS timeout, crypto policy or validation was weakened.
  Cipher metadata belongs to these diagnostic controls; the final matrix does
  not independently record/pin a negotiated suite.
- [The first active-static WSS attempt](retained-attempts/static-wss-owner-stack4096.json)
  drained/released the first server, then overflowed the **diagnostic**
  `httpd_test` stack on restart. The fixture's 4096-byte budget was smaller
  than the real startup owner's existing `BOARD_TASK_STACK_NETWORK=6144`.
  The corrected fixture uses that same 6144-byte budget and requires ordered,
  nonzero high-water samples bound to the successful restart. Observed samples:
  **before-start: 4664 free bytes of 6144, after-start: 2072 free bytes of 6144**. This is not worst-case or physical stack margin.
- A legacy combined uploads/reboot runner failed before compiling because its
  old network-source extraction marker is absent. It is not counted as a pass.
  [The current reboot lease suite](host/reboot-leases.json) instead compiles the
  complete current CYD reboot unit and unchanged C3 reboot slice successfully.

## Host and compiler checks

- [Static/service lifecycle](host/static-and-service.json): ASan/UBSan, startup
  rollback, blocked async owners, concurrent lifecycle rejection, retry after
  SDK join, stable boot identity, and **16 intended semantic negative controls**.
  [Earlier page/startup](host/earlier-page-and-startup.json) also ran 48 Node
  WebUI tests; its older lifecycle source is not relabelled as current coverage.
- [WebSocket DRAM](host/ws-dram-positive.json) and
  [RTC](host/ws-rtc-positive.json): **92 groups each**, including ten new
  graceful-stop groups; **14 compiled semantic negative controls**. See
  [handoff](host/ws-handoff.json) for original receipt hashes and limits.
- [TCP probe](host/tcp-probe.json): **12 ASan/UBSan cases and two intended
  compiled assertion rejections**. The exact tested sampling fragment remains
  unchanged in the final fixture; later UART/wrapper changes are not claimed
  tested by the older full-file hash.
- [Reboot ownership](host/reboot-leases.json): CYD and C3 each 208 lease and 208
  reserved-immediate scenarios, plus two deterministic CYD cancel/abort races;
  ten compiled semantic controls. The idle-cancellation notification race was
  fixed separately before this lifecycle feature.
- Driver pure tests: **18 base + 13 static-companion**, including malformed and
  missing stack/TCP evidence and refusal of success after incomplete cleanup.
- [Final Clang-Tidy](compiler/clang-tidy.json): **53 units, 77 warning occurrences,
  0 errors**, all complete. Diagnostic signatures match the earlier pass when
  shifted source lines are ignored. Existing warnings remain visible.
- GCC full application build succeeded. Build receipts
  [04](compiler/build-04.json), [07](compiler/build-07.json) and
  [08](compiler/build-08.json) bind distinct diagnostic images with the same
  production source. Build04 uses the original 4 KiB/10 ms fixture; build07
  uses 4 KiB/50 ms plus static/TLS observers; build08 uses 6 KiB/50 ms with
  restart stack observations. Absolute heap values across these fixtures
  should not be treated as production memory comparisons.

Raw working-source hashes and canonical-LF hashes are separate in the bindings.
The [Git binding](git-source-binding.json) checks the final implementation commit
after canonicalizing both sides; protected fixtures can retain CRLF Git blobs.
Git line-ending normalization does not relabel the original execution hashes.
The 504-file inventory covers tracked CYD/shared sources and two target hooks,
not a complete archive of external SDK/prebuilt libraries/toolchains.

## Reproduce locally

Run from the task checkout in PowerShell. Set the local SDK, fixed QEMU and ROM
paths; the QEMU executable must have SHA-256
`28068f674d06c4322aa72989756d7dd3734bb0d06c4aa1acf21b919ccb3465f4`.
Use ESP-IDF v6.0.2 commit `7101770dc6db2667b3c477cc31365dd1acd6db4e`,
the matching SDK Python environment, and `websockets==17.0.1`. The driver checks
the exact observer source hash. It creates a fresh local TLS identity, strictly
checks CA/name/date, pins TLS1.2 and disables ragged-EOF suppression. Private
keys/NVS/composed flash/raw logs stay in OS temp outside Git; do not copy their
location pointers into tracked results.

```powershell
$deps = $env:YORADIO_IDF_CACHE # local .idf cache path
$python = "$deps/tools-v6.0.2/python_env/idf6.0_py3.12_env/Scripts/python.exe"
$qemu = '.build/cdac-model24/fixed-self-clear/qemu-system-xtensa.exe'
$rom = $env:YORADIO_QEMU_ROM # local fixed-model ROM directory
$run = '.build/httpd-lifecycle-reproduce' # choose a fresh directory
New-Item -ItemType Directory -Path $run | Out-Null
Copy-Item tests/results/cyd-httpd-lifecycle-20261203/compiler/sdkconfig.gcc "$run/sdkconfig"
$hook = (Join-Path (Get-Location) 'tests/target/cyd_httpd_lifecycle_qemu/attach.cmake').Replace('\','/')
& ./idf/esp32-cyd2usb-native/build.ps1 -DependencyRoot $deps -AudioBackend continuous -BuildDirectory "$run/compiled" -Sdkconfig "$run/sdkconfig" -IdfArguments @('-D','IDF_TOOLCHAIN=gcc','-D',"CMAKE_PROJECT_yoradio_cyd2usb_native_INCLUDE=$hook",'-D','CYD_OPENETH_RX_BACKOFF=ON','build')
New-Item -ItemType Directory -Path firmware/development/esp32-cyd-httpd-lifecycle-reproduce -Force | Out-Null
Copy-Item "$run/compiled/yoradio_cyd2usb_native.bin" firmware/development/esp32-cyd-httpd-lifecycle-reproduce/app.bin
& $python -B tests/target/cyd_httpd_lifecycle_qemu/prepare.py --build "$run/compiled" --spiffsgen "$deps/v6.0.2/components/spiffs/spiffsgen.py" --output "$run/fixture" --large-static
& $python -u -B tests/run-cyd-httpd-lifecycle-qemu.py --build "$run/fixture" --qemu $qemu --rom $rom --output "$run/normal-ws" --transport ws --cycles 3
& $python -u -B tests/run-cyd-httpd-lifecycle-qemu.py --build "$run/fixture" --qemu $qemu --rom $rom --output "$run/normal-wss" --transport wss --cycles 3
& $python -u -B tests/run-cyd-httpd-static-quiesce-qemu.py --build "$run/fixture" --qemu $qemu --rom $rom --output "$run/static-ws" --transport ws
& $python -u -B tests/run-cyd-httpd-static-quiesce-qemu.py --build "$run/fixture" --qemu $qemu --rom $rom --output "$run/static-wss" --transport wss
& $python -B tests/test-cyd-httpd-lifecycle-qemu.py
& $python -B tests/test-cyd-httpd-static-quiesce-qemu.py
& $python -B tests/run-cyd-web-static.py --output "$run/host-static"
& $python -B tests/run-cyd-websocket.py --output "$run/host-ws-dram"
& $python -B tests/run-cyd-websocket.py --output "$run/host-ws-rtc" --rtc-status
& $python -B tests/run-cyd-httpd-probe.py --output "$run/host-probe"
& $python -B tests/run-reboot-leases.py --output "$run/host-reboot"
```

For each DRAM/RTC WebSocket host mode, repeat the runner with
`--shutdown-control <name>` for `wrong-code`, `skip-close`, `allow-commands`,
`drop-pending`, `skip-first-sweep`, `abort-frame`, and `skip-reply`. These
commands require compilation followed by the specific intended assertion;
an unrelated sanitizer/tool failure does not qualify a control.

Use fresh output directories and run guests/heavy builds serially. The final
saved diagnostic app is under
`firmware/development/esp32-cyd-httpd-lifecycle-qemu-20261203/app.bin`.
The full Clang command uses a separately configured clang build and
`tools/run_native_lint.py --build-dir <clang-build> --clang-tidy <SDK-clang-tidy> --output <fresh-output> --jobs 2`.
The [13 typed toolchain differences](compiler/toolchain-config-differences.json)
are retained separately from the eight OpenETH configuration changes.

## Limits

Classic dual-core ESP32, continuous DAC, RTC off, idle audio, restricted
loopback OpenETH, fresh synthetic TLS only. Production task/core bindings,
watchdogs, TLS budget and TCP MSL are unchanged. Server Close1001 and incoming
TLS close_notify EOF are observed; reciprocal TLS shutdown and packet FIN/ACK
are not. SDK join remains unbounded for arbitrarily blocked synchronous
handlers; host command durations include grace, quiesce, scheduling and probes.
The earlier 13-build matrix and full TLS/HE-AAC three-output results retain
their old source epoch. This narrower campaign does not requalify those images,
RTC runtime, real Wi-Fi/audio/OTA/sleep-wake, or physical timing.
