# Optional CYD WebSocket workspace in RTC SLOW

`CONFIG_YORADIO_WS_STATUS_RTC_SLOW` moves the streamed-status staging buffer,
two status snapshots, fixed client state and socket list out of ordinary DRAM.
It is experimental and disabled by default. Logical message capacity remains
5,120 bytes, the client limit remains two, and audio tasks keep their original
cores, priorities and stacks. No audio, DMA or codec buffer is moved.

## Current layout

The current five moved objects total **2,464 bytes**: the 1,024-byte staging
buffer, two 508-byte snapshots, 384 bytes of client state and a 40-byte socket
list (`1024 + 508 + 508 + 384 + 40`). The separate four-byte cached status length,
atomics, task-control state and display/DMA storage stay in ordinary DRAM. See
the [streamed-status implementation](../idf/esp32-cyd2usb-native/main/websocket_service.c)
and [streaming qualification](../tests/results/cyd-ws-streaming-20261126/README.md).

The final six matched production ELF pairs at build checkout `d40fc753`
are recorded in [the local final matrix](../tests/results/cyd-production-final-20261203/README.md).
Final matrix status: **13/13 PASS (12 CYD + 1 C3)**. Each row below
comes from its own accepted RTC image's `geometry`, bound to its real matched
normal image, compiler report and root execution status.

| Profile / output | Moved objects, B | DRAM BSS reduction, B | Heap-start reduction, B | Additional alignment, B | RTC used, B | RTC free, B | Separate reservation, B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vendor-pdm | 2464 | 2464 | 2464 | 0 | 2504 | 5664 | 24 |
| vendor-continuous | 2464 | 2464 | 2464 | 0 | 2504 | 5664 | 24 |
| vendor-legacy | 2464 | 2480 | 2480 | 16 | 2504 | 5664 | 24 |
| custom-flac-pdm | 2464 | 2464 | 2464 | 0 | 2504 | 5664 | 24 |
| custom-flac-continuous | 2464 | 2464 | 2464 | 0 | 2504 | 5664 | 24 |
| custom-flac-legacy | 2464 | 2464 | 2464 | 0 | 2504 | 5664 | 24 |

The moved objects total 2,464 bytes. Any larger DRAM BSS/heap-start reduction
includes that pair's measured linker alignment, not additional moved objects.
Do not copy one legacy profile's alignment to another profile. Static linkage
does not establish runtime available heap, a physical RAM margin or timing.
The 6,560-byte workspace below belongs to dated pre-streaming history. C3 is a
separate baseline, not a seventh classic-ESP32 RTC placement pair.

## Hardware and ownership

Classic ESP32 provides an 8 KiB RTC SLOW region at `0x50000000`. Both CPUs
can access it through the data bus, which supports byte, halfword and word
operations. RTC FAST has different CPU access restrictions and is not used.
See the [Espressif technical reference manual](https://documentation.espressif.com/esp32_technical_reference_manual_en.pdf),
system and memory chapter, and the [pinned SDK memory guide](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32/api-guides/memory-types.html).

The option is restricted to classic ESP32 with the ULP coprocessor disabled.
The normal linker enforces RTC capacity. RTC access is slower, and this
storage is not DMA memory. The HTTPD task retains exclusive ownership of the
workspace; atomics and task-control state remain in ordinary DRAM.

A successful new server registration clears the client slots. RTC state
can survive deep sleep while ordinary service flags restart; inheriting
old occupied slots would otherwise prevent fresh clients from connecting.
The host regression first reproduced this failure, then passed with the
clear in place. This simulates retained client state; it is not physical
deep-sleep qualification.

## Enable in an isolated build

From `idf/esp32-cyd2usb-native`, start with fresh configuration/build paths:

```powershell
.\build.ps1 -BuildDirectory build-wsrtc -Sdkconfig sdkconfig.wsrtc -IdfArguments @('-D','SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.ws-status-rtc-slow.defaults','build')
```

For either DAC, retain its own `-AudioBackend` selection and corresponding
`sdkconfig.dac.defaults` or `sdkconfig.legacy-dac.defaults` before the RTC
overlay in the defaults list. Do not substitute C3 hardware defaults.

## Current qualification

The [source `95672e8f` three-output Close regression](../tests/results/cyd-ws-close-20261126/README.md)
passes the ordinary **RTC-off** diagnostic PDM, continuous-DAC and legacy-DAC
workloads: complete 102,420-byte TLS/HE-AAC input, exactly 614,400 stereo PCM16
frames at 48 kHz with the recorded PCM hash, WebUI during playback and after
EOF, and two normally closed WebSocket peers. Final health is sampled after
the last asset/status requests and peer closures; allocation failures are zero
on all three outputs. Measured minimum heap is 4,104 / 3,548 / 3,260 bytes for
PDM / continuous / legacy respectively. This finite diagnostic workload does
not qualify production Wi-Fi, analog audio, a physical RAM margin or sleep/wake.

The later [actual-target WS/WSS evidence](../tests/results/cyd-ws-rfc-20261126/README.md),
published at `d40fc753`, uses the unchanged implementation `95672e8f` and evidence
checkout `162bdb72`. Its continuous-DAC, RTC-off image has idle audio. The
original WS and WSS matrices retain 84 PASS plus R06 INCOMPLETE; six new
pressure/drain/read-resume trials supply the missing R06 evidence. Together
they cover 85 defined cases per transport. This is not a rewritten all-green
original matrix or exhaustive RFC proof, nor a full-audio WSS cross-product.

Current published host reruns pass 82 ASan/UBSan groups in each DRAM/RTC mode.
The whole-service Stop/HTTPD join and its elapsed duration remain outside the
runtime matrices; the [scheduler notes](CYD_WS_SCHEDULER.md) distinguish local
producer polling from that unbounded SDK wait. The [local final matrix](../tests/results/cyd-production-final-20261203/README.md)
has status **13/13 PASS (12 CYD + 1 C3)**: six full CYD normal compiler
checks plus separate full C3 lint, and six focused affected-WebSocket whole-TU
RTC checks. The seven actual full reports total 381 project units, 23 SDK
frontend checks and 716 reviewed warning occurrences, with zero errors.
These are occurrence totals, not distinct warning sites; the historical 320/20
matrix below remains its dated result. ELF/image/OTA
and compiler frame limits do not prove worst-case stack depth or high-water.

The [canonical-LF scoped Stop suite](../tests/results/cyd-stop-poll-20261203/README.md) has status
**6/6 expected outcomes (2 positive PASS, 4 intended assertion rejections)**. Its controlled blocked producer requires
exactly 50 local `vTaskDelay(pdMS_TO_TICKS(10))` waits. It does not qualify whole-
service SDK HTTPD Stop/join or a global 500 ms elapsed bound. The public
`/api/native/stop` route remains audio-only; no public server-stop feature is added.
Physical Wi-Fi/audio, RTC timing and sleep/wake acceptance remain open.

## Historical pre-streaming checkpoints — `20261124` campaigns

The original measured workspace and diagnostic probe were larger:

The pre-streaming classic ESP32 workspace occupied 6,560 bytes. In the matched
PDM diagnostic ELF, both BSS and heap-start placement improved by exactly
6,560 bytes. The linked RTC region used 6,664 bytes, including the diagnostic
64-byte access probe and other SDK RTC data; 1,504 bytes remain below the
SDK's separate 24-byte reservation. These are this fixture's linker values,
not a general promise of available heap or RTC space in other builds.

The [24 November observations](../tests/results/cyd-ws-rtc-memory-20261124/README.md)
include original failed controls, full-application TLS/HE-AAC runs, live
WebSocket peers and linker geometry. Normal TCP settings remain 11,520-byte
RX, ten receive-mailbox entries and 5,760-byte TX. TLS capacities remain
16,384/4,096, with dynamic buffers and the separate static-RX-reserve option
disabled. Watchdogs remain five seconds / 300 ms and both CPUs stay enabled.

At that original RTC-on checkpoint, PDM and continuous DAC passed with two
live clients. Legacy DAC delivered all PCM and WebUI responses but retained
one recovered allocation failure; that resource result remains NONPASS.

The diagnostic RTC probe performs byte and string operations on both CPU
cores before the application test. Host tests pass 60 groups under ASan and
UBSan with the option both off and on. Normal-PDM Clang-Tidy completes all
53 units with zero errors and the same 100 previously reviewed warnings.
The host section attribute alone does not qualify target memory access.

OpenETH status capture now reads the actual Ethernet interface rather than
the absent Wi-Fi runtime. It reports no Wi-Fi profile or valid RSSI. This
replacement is confined to the diagnostic backend. The optional real
WebSocket peers continuously drain status, require newer receipts for each
idle/playing/EOF phase, send application `ping` commands in each phase, and
require a normal close. Existing PCM, TLS, asset and allocation gates remain.

The successful PDM repeat reached only 324 bytes of minimum free heap.
Passing this finite workload does not establish a robust margin for more
clients or different traffic. The option therefore remains experimental.

At this original runtime checkpoint, normal production exports were still
pending. Physical Wi-Fi/audio, RTC timing and sleep/wake testing remain open.
Extended custom Vorbis and private AAC work remain deferred.

The [shared-scheduler follow-up](CYD_WS_SCHEDULER.md) then freed additional
task memory and completed the legacy two-client workload without an allocation
failure. It retained an intermittent continuous-DAC output timeout as a
separate observation. The original RTC-placement outcomes above remain the
results of their own source revision and are not relabeled.

The [24 November production RTC matrix](../tests/results/cyd-ws-rtc-production-20261124/README.md)
supplied six real Wi-Fi applications from clean source `b65437a1b`:
vendor/custom FLAC on PDM, continuous DAC and legacy DAC. Each differs from
its [ordinary RTC-off counterpart](../tests/results/cyd-ws-production-20261124/README.md)
only by the RTC option, and recovered exactly 6,560 bytes of DRAM. In those
normal images RTC usage is 6,600 bytes plus the separate 24-byte reservation,
leaving 1,568 bytes; the diagnostic figures above include a 64-byte probe.
All six image/ELF/OTA/frame checks and focused WebSocket Clang checks passed.
The normal matrix separately completed full Clang. Those builds establish
configuration and linkage, not a new runtime memory margin or physical
qualification. The option remains experimental and off by default.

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

The [24 November matched RTC-off controls](../tests/results/cyd-openeth-no-rtc-20261124/README.md)
completed all three full TLS/HE-AAC/PCM/WebUI/two-peer workloads, but their
zero-allocation resource gates fail: legacy 171 failures / 964-byte minimum,
PDM 25 / 972, continuous DAC 35 / 2,312. Each last allocation is 1,512 bytes
with caps 6,144, while OpenETH RX-wait telemetry is zero. The original five
owners occupy 6,560 additional DRAM bytes; all other effective configuration,
tasks, TLS capacities and input data stay fixed. The independent 64-byte RTC
probe remains enabled: diagnostic RTC usage is 104 bytes plus the separate
24-byte reservation, leaving 8,064. GCC and focused Clang checks pass.
These NONPASS results are retained independently from the RTC-on successes;
neither the RTC option nor a new network/memory setting is promoted by them.
RTC-off PDM separately records 116 completion-notification drops in the later
last-reachable sample, versus zero at EOF, with zero write/timeout errors.
