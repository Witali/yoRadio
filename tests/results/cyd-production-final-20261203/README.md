# CYD and C3: final production evidence proposal

**Unpublished proposal.** All 13 rows require retained terminal compiler, image,
and root SDK receipts before this file can be generated.

The fixed campaign name contains `20261126`; it is a stable identifier.
Actual recorded root image qualification UTC dates: `2026-11-26`, `2026-11-27`, `2026-12-03`.
These dates distinguish the November 26/27 and December 3 executions.
The campaign name is not a claim that every build ran on November 26.
The actual recorded root image
qualification interval is `2026-11-26T21:53:24.916220+00:00` to `2026-12-03T18:02:21.788373+00:00`.
These are image qualification times, not invented compiler start times.

| Profile | Storage | App bytes | Min OTA free | Clang project units | SDK frontends | Reviewed warnings | Scope |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| vendor-pdm | normal | 1580976 | 188496 | 53 | 3 | 100 | full project |
| vendor-pdm | rtc | 1583440 | 186032 | 1 | 0 | 1 | one affected whole TU |
| vendor-continuous | normal | 1574928 | 194544 | 53 | 3 | 98 | full project |
| vendor-continuous | rtc | 1577392 | 192080 | 1 | 0 | 1 | one affected whole TU |
| vendor-legacy | normal | 1580544 | 188928 | 54 | 4 | 99 | full project |
| vendor-legacy | rtc | 1583008 | 186464 | 1 | 0 | 1 | one affected whole TU |
| custom-flac-pdm | normal | 1554256 | 215216 | 53 | 3 | 100 | full project |
| custom-flac-pdm | rtc | 1556720 | 212752 | 1 | 0 | 1 | one affected whole TU |
| custom-flac-continuous | normal | 1548160 | 221312 | 53 | 3 | 98 | full project |
| custom-flac-continuous | rtc | 1550624 | 218848 | 1 | 0 | 1 | one affected whole TU |
| custom-flac-legacy | normal | 1553760 | 215712 | 54 | 4 | 99 | full project |
| custom-flac-legacy | rtc | 1556224 | 213248 | 1 | 0 | 1 | one affected whole TU |
| c3 | baseline | 1523664 | 376880 | 61 | 3 | 122 | full project |

Seven normal/C3 checks are full-project Clang-Tidy audits. Six RTC checks
cover the one affected whole translation unit and compare its warnings
with the matching accepted normal check. RTC checks do not count as six
additional full-project audits. Existing reviewed warnings remain visible
in [the catalog](clang-warnings.json); zero errors is not zero warnings.

Each row records actual GCC object/dependency/response counts, compiler
dependencies, linked ELF size/hash, exact typed configuration comparisons, local app size/hash
and OTA headroom. CYD keeps two Xtensa cores at 240 MHz and its original
stream/decode/output core and stack bindings. C3 retains its own single
RV32 core at 160 MHz, SDK, board pins and policy; no CYD RTC layout or
Xtensa frame measurement is inferred for C3.

GCC closure counts cover the recorded compilation database and consumed
files. They do not reconstruct or recompile every prebuilt linker archive.

| CYD profile | Workspace objects | Normal span/padding | RTC span/padding | DRAM BSS reduction | Heap-start reduction | Alignment delta | RTC used/reserved/free/capacity |
| --- | ---: | --- | --- | ---: | ---: | ---: | --- |
| vendor-pdm | 2464 | 2480/16 | 2464/0 | 2464 | 2464 | 0 | 2504/24/5664/8168 |
| vendor-continuous | 2464 | 2480/16 | 2464/0 | 2464 | 2464 | 0 | 2504/24/5664/8168 |
| vendor-legacy | 2464 | 2480/16 | 2464/0 | 2480 | 2480 | 16 | 2504/24/5664/8168 |
| custom-flac-pdm | 2464 | 2480/16 | 2464/0 | 2464 | 2464 | 0 | 2504/24/5664/8168 |
| custom-flac-continuous | 2464 | 2480/16 | 2464/0 | 2464 | 2464 | 0 | 2504/24/5664/8168 |
| custom-flac-legacy | 2464 | 2480/16 | 2464/0 | 2464 | 2464 | 0 | 2504/24/5664/8168 |

The 2,464-byte workspace object total is not a universal DRAM gain.
The table derives every pair from its actual linked image geometry and
alignment. Static frames do not measure complete runtime stack depth.

Normal caches were deliberately reused for RTC and then archived behind
verified junctions. This proposal verifies retained normal/config/compiler
snapshots and exported bytes, plus actual archive receipts and selected RTC
archive bytes. It does not reinterpret the reused cache as the normal image.
Tool identities in the original reports describe the executables used then.
A missing historical runtime path is not revalidated or recreated today;
new executions record their actual current tool identities.

[Separate runtime links](runtime-links.json) retain the source-956 three-output
OpenETH TLS/HE-AAC, exact PCM, post-EOF WebUI and zero final allocation
failure results. Native WS/WSS evidence covers 85 defined cases per
transport by combining the unchanged 84-PASS/R06-INCOMPLETE originals
with six separately accepted R06/control runs. The WS/WSS evidence uses
continuous DAC, audio idle, RTC off and the recorded earlier evidence
checkout. It is not exhaustive RFC proof, C3 native qualification, or a
runtime test of each new production image.

No physical board acceptance is recorded. Physical Wi-Fi/audio/RTC timing, total
stack depth and whole-service Stop/join are outside this production matrix.
The previously deferred private Vorbis/AAC and extra FLAC scopes remain
deferred. Historical failures and incomplete raw matrices are unchanged.

This package contains sanitized JSON/Markdown projections only. App paths
identify local saved firmware; no app/ELF/NVS, private keys, raw configs,
MI/PCAP/UART, tool stdout/stderr, or factory or personal paths are copied.
Hashes labeled **private-original** bind retained raw private report bytes.
They are not hashes of these sanitized projections. `package.json` hashes
the actual new projection bytes. Final human content/history review and
a separate authorized publication action remain necessary.
