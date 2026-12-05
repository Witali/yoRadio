# Typed allocation ownership in the Small TV workload

`runtime_qemu.py --allocation-owners` adds schema 8 to the existing heap/TCP
workload. `start_runtime.ps1` forwards `-AllocationOwners` through the supervisor.
Duration, HTTP deadlines, workload cadence, snapshot stops and strict trend
criteria retain their existing meaning.

The initial supported image is the exact memory-fix ELF
`b8b831672455a13c7a74b56e2da5e1de05b064e8a17cd98ca84142d121749308`.
An unknown image is rejected before guest reads. Selected fields and inheritance
offsets come from that ELF's DWARF. Its linked SDK is
`9a97f6c54ec638111ce55cd36581b3c192f15207`; the relevant NVS, FreeRTOS and HTTPD
sources are hashed as inputs. The SDK and application are unchanged by observation.

## Owner references and synchronization

- `next_timeout` links actual `sys_timeo` objects. Observe only under the existing
  verified TCP/IP empty-mailbox gate. Each object requests 16 bytes. Read only
  its next link and linked handler address; never inspect its argument or payload.
- `NVSPartitionManager::instance` links storage objects, active/free pages and
  `HashListBlock` lists. Read only list links/counts and the append count, while
  the real NVS FreeRTOS mutex is unheld. Each cache block requests 128 bytes.
  Bound every list, verify both links and the tail, and validate each object
  against the actual live allocation. NVS keys, hashes and values are not read.
- Capture HTTPD's `httpd_data*` from `a0` once at the real `httpd_thread` entry,
  using a hardware breakpoint. Bind it to the current TCB and later verify
  `hd_td.handle`. Observe scratch pointer/current requested size only when that
  HTTPD task is blocked on a validated FreeRTOS event list. HTTP bytes are not read.

Every owner claim resolves through the same-stop ROM/linked TLSF inventory,
including actual capacity, allocation header and padding. Claims that overlap
another typed owner, cross allocations or use a dangling pointer are errors.
Unavailable actors are explicitly busy, with no invented zero inventory. All
busy samples remain in the original total-free/largest-block statistics.

## Evidence and limits

Schema 8 records the typed read transcript, root capture, exact owner ABI and
per-object requested/capacity/header sizes. `runtime_evidence.audit_run` derives
the layout again from the exact ELF and independently replays each claim. It
also retains the schema 3–7 paths, TCP gate, UART guard and frozen-input checks.

`allocation_owner_evidence_test.py` replays actual QEMU snapshots and rejects
unknown ELFs, bad layouts, missing/extra/reordered reads, forged owner/size/capacity,
cyclic timeout lists and overlapping NVS/HTTPD claims. A held-mutex model checks
that NVS becomes unknown without suppressing the other available actors. The
result binds the exact test/observer sources and input journal by SHA-256.

For trend attribution use the identical central observations as the original
free-heap median, preserving ambiguity for equal-free ties and busy actors.
Compare requested bytes, capacity/padding, counts and unclassified memory
separately. A rising unclassified component remains unresolved; a size match
alone does not assign an owner. Disappearance from one owner list alone does not
prove `free`: also check the live allocation inventory and its subsequent reuse.

A bounded 30-minute run can establish observed lifetimes and explain its flags.
It does not prove the absence of every leak, or 24-hour/physical-device stability.
