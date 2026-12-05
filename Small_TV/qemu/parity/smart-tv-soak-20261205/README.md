# 30-minute native QEMU workload, 5 December 2026

The requested 1800 guest seconds completed in 1800.1403 guest seconds and
2969.576010 host seconds. The unchanged `small-tv-esp32c2-advancedset` app
(`88927726d740…`) ran 246 cycles, 61 complete RGB JPEG uploads, 1962 HTTP requests
and 12 one-second virtual AP outages with observed guest disconnect/reconnect
and HTTP recovery. Every cycle changes one of four themes and five GIF choices.
The guest interval was five seconds, with an outage every 20 cycles. The
six-second guest HTTP bound and 120-second host watchdog were unchanged.

The functional workload, independent boot/panic guard, input identities and
all 247 heap topology snapshots passed verification. Owned VM/workload/guard
processes stopped. This is a native QEMU diagnostic, not physical-board or
24-hour H10 acceptance.

| Memory observation | Bytes |
| --- | ---: |
| Minimum sampled total free heap | 54792 |
| SDK sum of per-heap historical minima | 16796 |
| Minimum sampled largest contiguous free capacity | 48028 |
| Minimum task stack fill headroom (`settings`, allocated 2048) | 332 |

The SDK sum is not a simultaneous sampled global minimum. Its last decline
was observed at guest second 37.291148, with no later decrease. Stack fill
watermarks do not establish every possible interrupt/transient peak.

Memory review remains **open**. A 300-second warmup and three complete
500-second windows cover all 20 workload phases. These short diagnostic windows
do not change H10's existing hour-long defaults or its 24-hour requirement.

| Phase | First free-heap median | Second | Third | Flagged loss |
| --- | ---: | ---: | ---: | ---: |
| 15 | 70784 | 70782 | 70780 | 4 |
| 16 | 70792 | 70786 | 70780 | 12 |

Both phases have strictly declining medians. The losses remain within the
initial phase variations (12 and 132 bytes); the analyzer's flags are preserved,
not waived. Central allocated-block counts stay at 342, while consumed capacities
vary. Allocation ownership was not established, so this does not prove a leak
or its absence.

Largest-free-block medians also decline in phases 4, 5 and 13 (10500, 4498 and
244 bytes). In phase 4, first/last total free medians both equal 70760 bytes,
with 343 allocated blocks consuming 92488 bytes. The contiguous-block change
therefore reflects placement/fragmentation rather than 10500 bytes of total
retained heap loss. The observations do not establish its long-term behavior.
Raw phase/window rows and unchanged flags are in `heap-review.json.gz`.

An earlier, more intensive attempt used a 1.2-second interval. It was interrupted
at 796.78 guest seconds when the Windows supervisor could not replace its state
JSON (`ACCESS_DENIED`); it has no terminal workload footer and is not counted
toward the completed 30 minutes. Its 196 snapshots and one uninterrupted ROM boot
were verified. The reader/access-probe race was reproduced on the old module
and fixed in `58fbd226e`. Five focused real-handle checks and all ten existing
supervisor process/failure controls passed. Seven HTTP deadline controls passed.
The original reader's identity is unknown. All negative evidence is retained.

The optional TCP allocation decoder rejected this newer ELF before launching
a VM. Its guard was preserved. Supported scalar heap/stack and allocator
topology observation were used; no TCP-owner attribution is claimed.

The sibling [summary and manifest](../smart-tv-soak-20261205.json) records hashes
of every compressed file and its expanded bytes. Gzip files are deterministic
(`mtime=0`). `analyze_soak.py.gz` preserves the one-off short-window calculation
using the repository's unchanged `audit_run` and `analyze_trend` functions.
Full audit replay also needs the preserved local run directories, matching ELF,
SDK/ROM and frozen QEMU inputs under `.build/smart-tv-soak-20261205/` and
`.build/smart-tv-validation-20261205/`. Raw UART hashes are recorded, but raw UART,
flash, RAM/stack contents and HTTP bodies are not published in this bundle.
