# Stop polling: canonical LF host evidence

**Unpublished local proposal.** Six actual runs were checked against retained
records, source snapshots, compiled host ELF headers and runtime logs.
The receipts contain no execution UTC timestamps. Collection UTC: `2026-12-03T16:51:21.536109+00:00`.

| Case | Storage seam | Actual outcome | Groups / intended assertion |
| --- | --- | --- | --- |
| positive | dram | POSITIVE_PASS | 82 |
| positive | rtc | POSITIVE_PASS | 82 |
| loop51 | dram | INTENDED_ASSERTION_REJECTION | stop-poll-count |
| loop51 | rtc | INTENDED_ASSERTION_REJECTION | stop-poll-count |
| delay11 | dram | INTENDED_ASSERTION_REJECTION | stop-poll-delay-ticks |
| delay11 | rtc | INTENDED_ASSERTION_REJECTION | stop-poll-delay-ticks |

Both positives completed 82 fixture groups with ASan and UBSan.
Each negative compiled successfully, then failed at its specified assertion;
compiler, sanitizer and timeout failures were rejected as alternative causes.

The synchronized blocked producer test counts exactly 50 calls, each with
`pdMS_TO_TICKS(10)`, and total `50 * pdMS_TO_TICKS(10)` converted ticks.
The host seam defines `pdMS_TO_TICKS(value)` as `value`; it does not
measure physical 500 ms, target RTOS scheduling, or native whole-service
Stop/HTTPD join latency. The RTC option uses a host section attribute;
target RTC layout and physical timing are separate evidence.

The tested canonical LF harness SHA256 is `50817dd097096d132c1f79e7700d29a5893afcf174b7c8e9bf44a863d8364c91`.
It must be applied byte-for-byte only after the frozen production matrix.
The original tracked harness and original CRLF suite/proofs were preserved.
`sources.json` records raw and byte-only CRLF-to-LF source digests separately.

Reproduce from the repository root after installing that exact harness.
Use fresh output directories and the recorded source/runner bindings:

```powershell
python -B tests/run-cyd-websocket.py --output .build/stop-repro-positive-dram
python -B tests/run-cyd-websocket.py --output .build/stop-repro-positive-rtc --rtc-status
```

For each negative control, make a private copy of
`idf/esp32-cyd2usb-native/main/websocket_service.c`. Require exactly one
match and replace only the following expression:

| Control | Before | After | Expected assertion |
| --- | --- | --- | --- |
| loop51 | `attempt < 50U && atomic_load(&s_producers)` | `attempt < 51U && atomic_load(&s_producers)` | `stop-poll-count` |
| delay11 | `vTaskDelay(pdMS_TO_TICKS(10));` | `vTaskDelay(pdMS_TO_TICKS(11));` | `stop-poll-delay-ticks` |

Create the two private control copies with these one-expression checks:

```powershell
python -c "from pathlib import Path; b=Path('idf/esp32-cyd2usb-native/main/websocket_service.c').read_bytes(); old=b'attempt < 50U && atomic_load(&s_producers)'; assert b.count(old)==1; d=Path('.build/stop-controls'); d.mkdir(parents=True,exist_ok=True); p=d/'websocket_service-loop51.c'; assert not p.exists(); p.write_bytes(b.replace(old,b'attempt < 51U && atomic_load(&s_producers)'))"
python -c "from pathlib import Path; b=Path('idf/esp32-cyd2usb-native/main/websocket_service.c').read_bytes(); old=b'vTaskDelay(pdMS_TO_TICKS(10));'; assert b.count(old)==1; d=Path('.build/stop-controls'); d.mkdir(parents=True,exist_ok=True); p=d/'websocket_service-delay11.c'; assert not p.exists(); p.write_bytes(b.replace(old,b'vTaskDelay(pdMS_TO_TICKS(11));'))"
```

Use each control copy with the existing runner:

```powershell
python -B tests/run-cyd-websocket.py --output .build/stop-repro-loop51-dram --source-file .build/stop-controls/websocket_service-loop51.c
python -B tests/run-cyd-websocket.py --output .build/stop-repro-loop51-rtc --source-file .build/stop-controls/websocket_service-loop51.c --rtc-status
python -B tests/run-cyd-websocket.py --output .build/stop-repro-delay11-dram --source-file .build/stop-controls/websocket_service-delay11.c
python -B tests/run-cyd-websocket.py --output .build/stop-repro-delay11-rtc --source-file .build/stop-controls/websocket_service-delay11.c --rtc-status
```

A nonzero exit alone does not pass a negative control. Confirm successful
compilation and the exact expected assertion without sanitizer or timeout
failure. All paths above are constructed repository-relative reproduction
examples; original private argv and log bodies are excluded.

Hashes labeled **private-original** bind retained original bytes, including
private reports, logs and binaries. They are not sanitized metadata hashes.
`package.json` hashes the exact JSON/Markdown projection bytes in this
package. No raw binary, log, argv, local/home path or key body is copied.
This collection does not publish, upload, flash or change tracked files.
