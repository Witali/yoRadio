# CYD WebSocket status scheduling without a dedicated task

The CYD status poll previously reserved a 2,048-byte task stack solely to
enqueue HTTPD work every 100 ms. The new scheduler uses the existing ESP
Timer and default event-loop tasks. Status capture, commands and synchronous
frame sends still run on HTTPD; audio task bindings, the logical 5,120-byte
status capacity and two-client limit remain unchanged. The current streamed
status uses a 1,024-byte stage rather than a resident 5,120-byte rendering.
The optional RTC placement remains independent; the current five objects total
2,464 bytes. [RTC memory notes](CYD_WS_RTC_MEMORY.md) record each of the six
matched pairs' actual RTC usage/free/reservation and DRAM/alignment geometry.
Neither one legacy pair's alignment nor an old pre-streaming layout is a
substitute for another profile's measured result.

## Dispatch and backpressure

The timer uses task dispatch and `skip_unhandled_events`. Its callback only
posts a payload-free application event with a zero-tick wait. The event
handler enqueues HTTPD work. The pinned SDK's HTTPD enqueue uses a socket,
so it is deliberately kept outside the timer callback. See the
[ESP Timer callback rules](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32/api-reference/system/esp_timer.html#task-dispatch-specifics),
the [pinned event-post implementation](https://github.com/espressif/esp-idf/blob/7101770dc6db2667b3c477cc31365dd1acd6db4e/components/esp_event/esp_event.c)
and [HTTPD control socket](https://github.com/espressif/esp-idf/blob/7101770dc6db2667b3c477cc31365dd1acd6db4e/components/esp_http_server/src/util/ctrl_sock.c).

An atomic three-state owner tracks idle, event queued and HTTPD queued.
Repeated polls coalesce throughout both stages. A full event queue or failed
HTTPD enqueue returns to idle, allowing a later poll to retry. Late events
carry no server, descriptor or payload and cannot duplicate HTTPD work.
An event-post failure only releases an event-stage reservation: it must
preserve work that a concurrent late event has already handed to HTTPD.

The default event loop is already created by network startup. One handler
registration has process lifetime and is reused across failed starts and
Stop/restart. This avoids unregistering while unrelated network callbacks
hold the loop. The timer instance is created per successful start attempt
and deleted on stop; create/start/delete failures retain retryable state.
Lifecycle calls use the serialized web-service startup/stop/rollback owner;
producer callbacks can run concurrently on the other CPU.

## Stopping safely on both CPUs

Stopping an SDK timer is not treated as joining a callback. An atomic
admission bit and reference count cover both producer callbacks. Stop first
closes admission, then stops the timer and performs at most 50 local polls,
each calling `vTaskDelay(pdMS_TO_TICKS(10))` while admitted callbacks remain.
If all 50 polls are needed, the maximum requested local delay sum is
`50 * pdMS_TO_TICKS(10)` converted ticks. It does not impose a 500 ms bound on
whole-service elapsed time; scheduling and timer APIs can add time. A timeout
retains the timer/server state and rejects restart or server release until
cleanup succeeds. A stopped timer whose deletion fails also remains available for cleanup retry.

Callbacks that arrive after admission closes cannot touch the server.
After the producers drain, event-stage work can be discarded; already
queued HTTPD work remains owned by HTTPD. Its normal server-stop join still
precedes `websocket_service_server_stopped`. A late event after restart can
only trigger a current, coalesced poll rather than use an old server handle.

The [pinned SDK HTTPD stop implementation](https://github.com/espressif/esp-idf/blob/7101770dc6db2667b3c477cc31365dd1acd6db4e/components/esp_http_server/src/httpd_main.c#L545-L592)
waits for `THREAD_STOPPED` without a deadline. The separate
[HTTPD lifecycle campaign](CYD_HTTPD_LIFECYCLE.md) now tests real joins and
restarts with active WS/WSS. Normal peer Close exchanges and the local
producer-poll limit do not establish a server-stop deadline.

The internal `web_service_stop()` uses `websocket_service_close_clients()`
before SDK join. Closing mode prevents new application frames/upgrades while
allowing an already-started frame and peer Close/control traffic to finish.
An HTTPD-owned sweep sends Close 1001; queued/inflight sweeps retain ownership
on timeout. A peer that ignores a completed sweep can eventually use SDK
transport fallback. Static-file async ownership is separately drained before
the SDK can free sessions. See the lifecycle document for retry ordering.

The new [canonical-LF host poll regression](../tests/results/cyd-stop-poll-20261203/README.md)
has status **6/6 expected outcomes (2 positive PASS, 4 intended assertion rejections)**. Two positive DRAM/RTC cases
use a genuinely synchronized blocked producer and assert exactly 50 local waits,
each `pdMS_TO_TICKS(10)`, with the corresponding converted-tick sum. Four
loop51/delay11 negative controls must fail their intended count/delay assertions,
with no sanitizer failure substituted. The canonical-LF harness was tested before tracked-harness application;
only the recorded exact LF body is eligible for that application. This finite host contract does
not measure physical elapsed time or qualify the target's whole-service Stop.
The public `/api/native/stop` endpoint is audio-only; no new public HTTPD/server-
stop feature or bounded native SDK join is implied.

Recorded Stop execution UTC is absent in the retained receipts; the package
collection UTC is `2026-12-03T16:51:21.536109+00:00`. Collection time is not
an invented test execution timestamp.

## Earlier qualification boundary — implementation `95672e8f`

The [source `95672e8f` Close/resource campaign](../tests/results/cyd-ws-close-20261126/README.md)
passes full TLS/HE-AAC, exact PCM, WebUI after EOF and two normal peer closes
on all three **RTC-off** outputs, with final allocation failures zero. Current
host ASan/UBSan reruns pass 82 groups in both DRAM/RTC modes. These update the
finite-workload result; they do not retrospectively prove the cause of the
earlier continuous-DAC timeout or establish physical timing/RAM margin.

The [actual-target WS/WSS campaign](../tests/results/cyd-ws-rfc-20261126/README.md)
was published at `d40fc753` for implementation `95672e8f`, evidence checkout
`162bdb72`, continuous DAC and RTC-off with idle audio. Together the original
84-PASS-plus-R06-INCOMPLETE matrices and six subsequent pressure/control runs
cover 85 defined cases per transport. Drained/read-resume controls close
normally; withheld readers exercise the recorded timeout/abort path. This is
not exhaustive RFC execution coverage or a three-output full-audio WSS claim.

The [local final production matrix](../tests/results/cyd-production-final-20261203/README.md)
has status **13/13 PASS (12 CYD + 1 C3)** and separates six full CYD normal
lint rows, the full C3 baseline and six focused affected whole-WebSocket-TU RTC
checks. Actual full-lint aggregates are 381 project
units, 23 SDK frontend checks,
716 reviewed warnings and 0 errors.
The [RTC notes](CYD_WS_RTC_MEMORY.md) cite each pair's measured geometry.
Compiler frame-limit checks concern recorded compiled frames; they do not prove
worst-case call depth, task high-water or physical timing. Image/ELF/OTA,
runtime and physical acceptance remain separate. Whole-service Stop/SDK HTTPD
join was not tested by that production matrix or the host poll-count gate.
The new lifecycle campaign has its own source bindings and runtime scope;
the older 13-build and full-audio results do not qualify these newer sources.

## Historical qualification — `20261124` campaigns

At the 24 November scheduler checkpoint, host ASan/UBSan tests passed 64 groups for the actual production core with deferred event
and HTTPD seams, a real concurrent blocked producer, local producer polling and Stop/retry,
late events, startup/delete failures, event-queue pressure and coalescing.
The failed-post/late-event interleaving first reproduced duplicate HTTPD
work, then passed after conditional reservation rollback replaced an
unconditional idle store.
Two exact negative variants omit stop drainage or event coalescing; both
fail their intended assertions. The previous task implementation still
passes its original 60 groups with the updated harness.

Actual memory savings and full TLS/HE-AAC, live-client and WebUI results
must be read from the accompanying saved SDK/QEMU observations. Removing
the nominal stack also removes a task control block, while the new timer,
handler and admission state consume memory. Neither the stack constant nor
a host result alone establishes recovered target heap or physical timing.
Physical Wi-Fi/audio and realistic network contention remain separate.

The [SDK/QEMU observations](../tests/results/cyd-ws-shared-scheduler-20261124/README.md)
show 17 initial tasks instead of 18 and 1,872–2,156 more free bytes in early
snapshots. All three outputs had a complete HE-AAC pass at that source checkpoint;
one continuous-DAC output timeout is retained separately, so repeatability
is still open. [Six ordinary production exports](../tests/results/cyd-ws-production-20261124/README.md)
and [six opt-in RTC exports](../tests/results/cyd-ws-rtc-production-20261124/README.md)
were saved from clean `b65437a1b`. Full normal Clang covers 320 project
units and 20 SDK frontend checks without new warnings or errors; the RTC
matrix additionally checks the changed whole WebSocket unit in all six
profiles. Image, ELF, OTA and static-frame checks do not replace runtime
or physical acceptance.

The [24 November exact-length OpenETH RX follow-up](../tests/results/cyd-openeth-rx-exact-20261124/README.md)
passed the complete TLS/HE-AAC/two-client workload on PDM, continuous DAC
and legacy DAC, plus a preselected legacy repeat, with zero allocation failures.
Only the diagnostic Ethernet driver changes; the normal network settings,
RTC-on workspace, application sources and audio task bindings stay fixed.
Earlier failures keep their original states. That follow-up did not qualify RTC-off
HE-AAC headroom, production Wi-Fi, physical DMA/audio or sleep/wake behavior.

The original final EOF health sample preceded the last asset read and peer
closure. The [24 November post-close controls](../tests/results/cyd-openeth-rx-exact-20261124/post-eof-native/matrix-summary.json)
then independently qualified that last interval on all three outputs: complete
TLS/HE-AAC/PCM/WebUI, zero allocation/write failures, and unchanged boot/EOF
generation. The PDM completion-notification counter rises from zero at EOF to 89
after close, separately from memory/write errors; physical timing remains open.

The [24 November RTC-off controls](../tests/results/cyd-openeth-no-rtc-20261124/README.md)
passed complete TLS/HE-AAC/PCM and WebUI on all three outputs, but retain
171/25/35 allocation failures on legacy/PDM/continuous. Those ordinary DRAM
resource results remain NONPASS for that source and fixture; RTC-on success
does not relabel them.
