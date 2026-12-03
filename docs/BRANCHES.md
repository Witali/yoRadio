# Branch catalog

Snapshot: **2026-12-03 16:33:20 UTC**, read from the existing main worktree before this catalog commit.
Scope: **157 local branches** (`refs/heads/`) and **67 remote-tracking refs** (`refs/remotes/`), **224 entries total**. Symbolic HEAD aliases are included in the remote count.

The last remote refresh was `git fetch origin` on 2026-12-03. Other remotes were not fetched; their tracking refs may be stale. This inventory does not authorize changes to remote refs. Tags, stash and other ref namespaces are outside the branch catalog.

Purpose clues below are actual tip subjects and are inference only unless explicit context is given. Branch names, subjects and upstream configuration alone do not establish publication, merge acceptance or current activity. Worktree presence records a checkout, not human activity. Machine paths, author identities and remote URLs are omitted.

## Established context

- `main` is the integration branch. Its pre-catalog tip is `3e880b314851e6e08fe8fbfdcb38882300a8eec8`; this catalog commit advances it after the snapshot.
- On 2026-12-03 the user authorized merging all Small TV changes into main and pushing main. All 84 known Small TV / Smart TV refs are contained in main via `codex/small-tv-parity-20261103` / `244fa2781`. See `Small_TV/SMART_TV.md` for scope and the duplicate local-file review.
- `codex/recover-runtime-observer-pre-amend` retains historical merge `4d2e95555`. Its amended replacement `8fecd9e12` is in main. Their trees differ only by removed conflict markers in `Small_TV/src/WORK_LOG.md`; no useful Small TV changes are missing from main.
- Earlier established CYD context: `codex/cyd-espressif-vorbis` is the CYD transfer direction documented in `docs/ESP32_CYD_C3_TRANSFER_PLAN.md`; `codex/esp32-cyd-c3-review` retains the earlier custom-arithmetic direction, with extended custom Vorbis deferred in `docs/CYD_VORBIS_EXTENDED_DEFERRED_20261028.md`. Current human activity was not audited.
- Other branches retain their existing purposes as suggested by tip metadata; no unrelated implementation was merged or branch deleted by this task.

## Local branches

Names are relative to `refs/heads/`. Upstream is local configuration, not proof of publication.

| Branch / ref | Tip commit | Purpose clue from tip metadata | Known context / checkout | Upstream ref |
| --- | --- | --- | --- | --- |
| `codex/aac-memory-experiments` | `1b1fc5db80ba667dfa0e1e1f0f6dd6f51b74ef2a` | Record the compact build flash configuration accurately | Activity unknown | Not configured |
| `codex/aac-storage18` | `6c21c8a96388cad611e72bff0d6e905c5ba12e1c` | Record physical RX packet pool sizing measurements | Activity unknown | `refs/remotes/origin/codex/aac-storage18` |
| `codex/aac-symbolic-offsets` | `f23532356a4ebb93617388f8a976eb432fcf5d94` | Name verified AAC core and bitstream fields in decompilation | Activity unknown | `refs/remotes/origin/codex/aac-symbolic-offsets` |
| `codex/ap-touch-reconnect` | `f5461edb2dbffdcd1e0888281cf0aa11b4388bde` | Initialize player display after AP reconnect | Activity unknown | Not configured |
| `codex/audio-level-led` | `754032a34cc4e6111565e32a54158e949305667c` | Drive onboard LED from audio peaks | Activity unknown | Not configured |
| `codex/audio-normalization` | `c20c3bb0362be2e634f6840953452ef44912ed58` | Expose audio normalization in WebUI | Activity unknown | Not configured |
| `codex/audio-switch-fade` | `0bb29e37988c75317c502904e8d4d2e7950ad019` | Fade audio smoothly around source changes | Activity unknown | Not configured |
| `codex/benchmark-c3-mp3-decoders` | `82aa6ca5ec8bff4495f328c43dfbdf69125f3d28` | Benchmark all ESP32-C3 MP3 backends | Activity unknown | Not configured |
| `codex/boot-button-control` | `34055bcc13865516bb2d5fad33e7d12bb558b8d9` | Add one-button controls for ESP32-C3 radio | Activity unknown | Not configured |
| `codex/button-navigation-status` | `46e121eeeed5905f8d4ad98e39fbfc957a85b103` | Add optional native rotary encoder support | Activity unknown | Not configured |
| `codex/c3-codec-optimization-review-20261023` | `123490a13267d659342bfcee20dbc9afeff6320e` | docs(esp32c3): prioritize codec optimization experiments | Activity unknown | `refs/remotes/origin/codex/c3-codec-optimization-review-20261023` |
| `codex/cleanup-preserve-local-work` | `3f68047fbbf2adb4865e8b6cae8be07b81cd0db1` | Archive Small TV ESP32-C2 flash backup | Activity unknown | `refs/remotes/origin/codex/cleanup-preserve-local-work` |
| `codex/codec-arena` | `e7e123490c24b9a265a71c2b3f37c160960aac57` | Add shared arena for audio decoders | Activity unknown | Not configured |
| `codex/confirm-destructive-settings` | `37a737193d3be0e278f34de3b1c2a94a0ca0599d` | Require double SPIFFS format confirmation | Activity unknown | Not configured |
| `codex/core-task-isolation` | `0582b578dca7075686a3153dba6968d239d0f00b` | Archive DAC firmware 0.9.722 | Activity unknown | `refs/remotes/origin/codex/core-task-isolation` |
| `codex/cpu-profile-radio` | `13f223a9fa48842f5e66a74f8dc6d66bac38ed54` | Add FreeRTOS task load diagnostics | Activity unknown | Not configured |
| `codex/cyd-espressif-vorbis` | `d40fc753b7b1b736ed02e986bdc374f1686f0eb2` | Qualify CYD WS and WSS backpressure in QEMU | Activity unknown; Worktree present; activity unknown | `refs/remotes/origin/codex/cyd-espressif-vorbis` |
| `codex/cyd-native-port-todo` | `e0af45b6ed3c6482837c8e77a2123ef225a7073a` | Document CYD native porting TODO | Activity unknown | Not configured |
| `codex/cyd-ogg-production-20261104` | `aa3103d0361c5f57afb021e124851bc5a09666c8` | test: qualify enabled CYD multichannel normalization | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/cyd-sd-playback` | `b83e3b119fc8a3334cbd78d2b8a5a0b87541645d` | Document and test CYD SD playback | Activity unknown | `refs/remotes/origin/codex/cyd-sd-playback` |
| `codex/dac-silence-on-underrun` | `effc6de37d9203cba300d4aec7cf684cf695932f` | Keep internal DAC at midpoint during stream gaps | Activity unknown | Not configured |
| `codex/decoder-memory-cleanup` | `458a7fe2083286f320a79040e9bbae8cbbb17b59` | Fix decoder cleanup and host connection leaks | Activity unknown | Not configured |
| `codex/display-spi-80mhz` | `4d28afb892900511786fe217899df7d8ef7922a0` | Run display SPI at 80 MHz | Activity unknown | Not configured |
| `codex/esp-idf-minimal` | `fa6f36ee90abf28842ad129f8054cef59845eebb` | Add ESP-IDF PDM audio backend | Activity unknown | Not configured |
| `codex/esp-idf-native` | `782c2973cc2542e6a960f5d826bf152f99c2ae93` | Add x16 oversampling to legacy DAC | Activity unknown | `refs/remotes/origin/codex/esp-idf-native` |
| `codex/esp32-cyd-c3-review` | `fffe2bed519e33236b106283a840adecd784067e` | test: preserve ESP32 and C3 arithmetic qualification | Activity unknown | `refs/remotes/origin/codex/esp32-cyd-c3-review` |
| `codex/esp32c3-board-docs` | `559ed7521912b4ba90f054c1d982702409eb879b` | Document ESP32-C3 OLED board hardware | Activity unknown | Not configured |
| `codex/esp32c3-deep-sleep-clock` | `2e4e72111dbe9cde7562135cc329142035f2b595` | Save ESP32-C3 deep-sleep clock development firmware | Activity unknown | `refs/remotes/origin/codex/esp32c3-deep-sleep-clock` |
| `codex/esp32c3-disable-equalizer` | `4dd1ef2d7efdc2109313e9a0dd591c0f3c95504f` | Disable equalizer on ESP32-C3 OLED | Activity unknown | Not configured |
| `codex/esp32c3-espressif-mp3-default` | `b412761a820f7843e06e978d91ff4a1925aa4a6b` | Archive ESP32-C3 Espressif MP3 production image | Activity unknown | Not configured |
| `codex/esp32c3-fix-eof` | `04b785496e64fe86faf067e7902971b6b39a549a` | Record FLAC pipeline and HTTP read diagnostics | Activity unknown | Not configured |
| `codex/esp32c3-fix-i2s` | `9e125a9c463e3512b4c0e3cad1161c9a47a49eb2` | Bind SACK diagnostic pins and require guarded preflight | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-fix-memory` | `d69ffc0943b926c123e2edf5773d7e8e10224c32` | Record diagnostic C3 historical and current heap comparison | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-flac-heap-trend` | `41c568dab63405a9e3a3fdb1e6875fc25f3ee23c` | Record bounded FLAC heap oscillation behind median trend flag | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-flac-reserve-candidate` | `c480c635084376f3a17c37682d26b3cd5c4c4a66` | Replay preflight observer on saved V3 seed data | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-flashing-guide` | `ab433505b656862d6ee42c910ee53db327591b2f` | Document tested ESP32-C3 flashing and November candidate | Activity unknown | Not configured |
| `codex/esp32c3-idf-native` | `c762accef169789138eee6c2b652583ca7a371d5` | Replace firmware float math with fixed point | Activity unknown | Not configured |
| `codex/esp32c3-idf-upgrade` | `bb1928323648094e8048e7d7c95a2f67b74d7039` | test(esp32c3): retain focused AAC-LC repeat evidence | Activity unknown | `refs/remotes/origin/codex/esp32c3-idf-upgrade` |
| `codex/esp32c3-matched-opus-20261123` | `bdaf987e0f7ba22c67270327d5c5591433a1566b` | test: add isolated matched Opus evidence for November 23 | Activity unknown | Not configured |
| `codex/esp32c3-memory-stability` | `ec0611e9e3eabedadc34b1eedf35f949421f4b7f` | Stabilize mixed-codec transitions on ESP32-C3 | Activity unknown | `refs/remotes/origin/codex/esp32c3-memory-stability` |
| `codex/esp32c3-november-qio-test` | `e760ff26eac60a957208f7a47c6fa7b7828429aa` | Preserve sanitized TCP and ETL fault chronology | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-oled-usb-reset-skill` | `e012c52a17d7526ea611f8c68c7af4d5886a8e70` | Add ESP32-C3 OLED USB reset skill | Activity unknown | `refs/remotes/origin/codex/esp32c3-oled-usb-reset-skill` |
| `codex/esp32c3-ondata-diagnostic` | `cdbd76238336edd45ba1a880e2aa12c762528a79` | Preserve sanitized TCP and ETL fault chronology | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-opus-input-review` | `76c4537bb0449e88c90d9a9daa7bc0d8a86163a3` | Separate Ogg retry loss episodes from prolonged delivery delays | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-ota-contract-fix` | `ac1e44fd3cd899c18508456249099115dac4d91b` | Record exact FLAC input reserve bounds and lifecycle coverage | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp32c3-overclock-profile` | `51efd6acdf6958f6faeed9b852a8588f2347daed` | Widen ESP32-C3 OLED clock digit spacing | Activity unknown | Not configured |
| `codex/esp32c3-power-saving-plan` | `34c876b5bf392a1e062b11a0b7d08abd23025585` | Document ESP32-C3 power saving plan | Activity unknown | Not configured |
| `codex/esp32c3-qemu-profile` | `e0f86c32c4c7aec64fa5602e34ede4584a33e0dc` | Use emulated SSD1306 over I2C in QEMU | Activity unknown | `refs/remotes/origin/codex/esp32c3-qemu-profile` |
| `codex/esp32c3-rtc-crystal` | `4f1626f6e2714a88ffebcb0bb296ad5e19ee8259` | Record user confirmation of the OLED clock font | Activity unknown | `refs/remotes/origin/codex/esp32c3-rtc-crystal` |
| `codex/esp32c3-sntp-lifetime` | `da228d10817ba409290f8a0eddf86f0a194d668c` | Save verified ESP32-C3 production image | Activity unknown | Not configured |
| `codex/esp32c3-stereo-pdm` | `0f22b04208653a3676a47b3975bce0c643554760` | Add self-contained ESP32-C3 build setup | Activity unknown | `refs/remotes/origin/codex/esp32c3-stereo-pdm` |
| `codex/esp32c3-stream-format` | `f2c96781d6e3958791a0cab7340865e151ec6b0d` | Add compact AAC SBR owner experiment | Activity unknown; Worktree present; activity unknown | `refs/remotes/origin/codex/esp32c3-stream-format` |
| `codex/esp32c3-tls-cpu-profile` | `9fdb25a5924f52c75abd0f9e1db7706d50e94302` | Add opt-in ESP32-C3 CPU profiling | Activity unknown | Not configured |
| `codex/esp32c3-webui-ota` | `ddda1f66d9afc63ace4f320d836a6d08fe9a5fe1` | Plan WebUI toggle for ESP32-C3 deep sleep | Activity unknown | Not configured |
| `codex/esp8266-integration-20261025` | `09bbdf768f78aa8055a09ffac95bdf544e1e6718` | Record ESP8266 integration decisions and verified QEMU evidence | Activity unknown | Not configured |
| `codex/esp8266-native-port` | `73ed2d23d5586338a41038b212ef01a37f60ca60` | Serve ESP8266 WebUI assets on the HTTP task | Activity unknown; Worktree present; activity unknown | `refs/remotes/origin/codex/esp8266-native-port` |
| `codex/esp8266-opus-asm` | `80375a6453409e81e88aad621a0b38140c038849` | Validate uniform N4 lookup in QEMU and record next experiment | Activity unknown; Worktree present; activity unknown | `refs/remotes/origin/codex/esp8266-opus-asm` |
| `codex/esp8266-output-baseline` | `c1a5a38c6f2af070516db0d22d445f022784bcbe` | Measure ESP8266 SPI PDM wait failures | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/esp8266-stage-profile` | `10d1a82986092111517d8f110b904596f211cf04` | Archive verified ESP8266 production firmware | Activity unknown | `refs/remotes/origin/codex/esp8266-stage-profile` |
| `codex/esp8266audio-webradio` | `8b600bcf22c319afdf25f5b99fc5284cf8fed3fb` | docs: save physical RCPDM Simple unroll4 speed results and images | Activity unknown | `refs/remotes/origin/codex/esp8266audio-webradio` |
| `codex/firmware-changelog` | `36c20ef053ec13d18019fb193d907f20b3fa7d69` | Document verified ESP32-C3 production image | Activity unknown | Not configured |
| `codex/fix-c3-audio-starvation` | `c1f07aade3a452c65c94ba890e7b56de4f1773cc` | Use Helix MP3 by default on ESP32-C3 | Activity unknown | Not configured |
| `codex/fix-c3-boot-interrupt` | `c8646b2c94f0d09277b90a95c21ac80cc66d8a91` | Handle C3 BOOT button with GPIO interrupts | Activity unknown | Not configured |
| `codex/fix-current-station` | `9e141038dc96b22704402f171aa9808875d01d1b` | Avoid AAC heap fragmentation after TLS | Activity unknown | Not configured |
| `codex/fix-playlist-garbage` | `6397b5ab025e0fbb3166b96dee0d544467f314ab` | Merge curated stations into generated playlist | Activity unknown | Not configured |
| `codex/fix-radio-decoder-oom` | `c791b3db780ad2fce00bba417a3633240c741c0f` | Use minimp3 by default for memory-constrained streams | Activity unknown | Not configured |
| `codex/fix-stereo-vu-scale` | `a2d3ee8b3148390b7eec6e0eb83e40ae14c9d593` | Fix stereo VU meter scaling | Activity unknown | Not configured |
| `codex/fix-unicode-dashes` | `c3d9fffd835a4ff75e01c3484ec6293b18b2e731` | Render Unicode dashes correctly | Activity unknown | Not configured |
| `codex/fix-wav-pdm-crash` | `2088c2b9cdb09b49c58905c481939985779094bb` | Fix WAV playback buffer corruption | Activity unknown | Not configured |
| `codex/fix-webui-playlist-reconnect` | `14a83166dd802ea7f8147d1d0cb0c743e72944d4` | Fix WebUI playlist loss on reconnect | Activity unknown | Not configured |
| `codex/improve-aac-quality` | `b88ca59796e77de9ab1f2e8a766a320978149a6e` | Make WebSocket test line-ending agnostic | Activity unknown | Not configured |
| `codex/integrate-recommended-worktrees` | `2448f205f14b7e6c924e58ebc899ffbe461213dd` | Use a safe DAC startup clock | Activity unknown | Not configured |
| `codex/integrate-selected-worktrees` | `1f2e82a8644206d8bd6991f9df38a5f45953c338` | Align firmware manifest with current production image | Activity unknown | Not configured |
| `codex/integrate-verified-worktrees-20261020` | `678f6ac37d701d9280a9b22d02b5a6f8dcced25c` | docs(small-tv): record verified worktree integration | Activity unknown | `refs/remotes/origin/main` |
| `codex/magic-eye-visualizer` | `46b27ccf8d27990efd9f1005e14bbe85e2225f68` | Save validated magic-eye firmware and usage guide | Activity unknown; Worktree present; activity unknown | Not configured |
| `codex/merge-c3-idf-20261013` | `5ed11f32fafdef8804ffedfe31666db3e850a117` | Accept and document verified C3 production playback profile | Activity unknown | Not configured |
| `codex/merge-c3-optimizations` | `ff490cd403415e728b22d16096b03b8c4d033725` | Save deployed C3 main production firmware and OTA verification | Activity unknown | Not configured |
| `codex/merge-clock-spacing` | `388e1a6bafebd8c2d5eea4cc09cfc34b88e0aac3` | Save ESP32-C3 OLED clock spacing production image | Activity unknown | Not configured |
| `codex/merge-esp32c3-deep-sleep-clock` | `323adfd9a6322fcb63b98e8543cb42b15d51f074` | Merge ESP32-C3 deep-sleep clock into main | Activity unknown | Not configured |
| `codex/merge-esp8266-main` | `9aa3317a413cb2a7625c9b57fc70479bffecb33e` | docs: record ESP8266 integration audit and full regression results | Activity unknown | Not configured |
| `codex/merge-overclock-build-firmware` | `b3a1557696259e692af45b1b5fe516c8fe454171` | Archive ESP32-C3 production and development images | Activity unknown | Not configured |
| `codex/native-encoder-support` | `46e121eeeed5905f8d4ad98e39fbfc957a85b103` | Add optional native rotary encoder support | Activity unknown | Not configured |
| `codex/normalize-utf8-display` | `961858e7a9d43a107a07bcfda52b86331a743264` | Normalize common UTF-8 display characters | Activity unknown | Not configured |
| `codex/normalizer-startup-optimization` | `9899b9ad6cddecc439f87e7576f4b68e95031bf2` | Increase startup stream headroom | Activity unknown | Not configured |
| `codex/normalizer-target-time` | `8410f4a6d268fcbed5f301b3644e4b1bc57a66da` | Add configurable normalization target and timing | Activity unknown | Not configured |
| `codex/oled-idle-clock` | `de6e9b55943e1db4ccf4ba850d8195ac96733fe4` | Add OLED clock screensaver mode | Activity unknown | Not configured |
| `codex/pdm-48k-upsampling` | `a3fe987256c2edae77104061700dd2b74ed1aac7` | Serialize WebSocket client broadcasts | Activity unknown | `refs/remotes/origin/codex/pdm-48k-upsampling` |
| `codex/pdm-adaptive-clock` | `51d35427dcb528cee35a0d8ae2fefccbcfc45f60` | Document confirmed PDM noise fix | Activity unknown | Not configured |
| `codex/pdm-mono-switch-mix` | `ca8140400ed2b7d8eb287afa837d69ff53975c3a` | Avoid redundant PDM mono mixing | Activity unknown | Not configured |
| `codex/pdm-noise-reduction` | `bfde64d584401ffb6999ab02bf0db1659535b815` | Remove PDM low-pass filter | Activity unknown | Not configured |
| `codex/persist-native-settings` | `801fea71937f59bbc3dcfab22c9b5cac3200fefd` | Persist native audio settings across restarts | Activity unknown | Not configured |
| `codex/recover-cleanup-20261018-esp32c3-idf-upgrade-2c72475` | `2c72475ab46954d3fc977f440b9cae02955389bb` | Add experimental input-buffer reclamation for TLS | Activity unknown | Not configured |
| `codex/recover-runtime-observer-pre-amend` | `4d2e9555549127fbe7a631205df33365ca5cab6c` | Integrate runtime observer with HTTP regression work | Retained historical pre-amend snapshot; corrected equivalent is in main | Not configured |
| `codex/replace-low-rate-101` | `52858d9e17ef1792ae3c32fb655f9729662656b8` | Optimize 101.ru quality fallbacks | Activity unknown | Not configured |
| `codex/reset-normalizer-on-station-change` | `9dd8363a452e1ededed916333cf90e3adb9ce0d1` | Document ESP32-C3 task scheduling | Activity unknown | `refs/remotes/origin/codex/reset-normalizer-on-station-change` |
| `codex/restore-adaptive-vu` | `9260fda8424c9672d1866b4ad927516f7cd20b9d` | Restore adaptive VU meter scaling | Activity unknown | Not configured |
| `codex/show-aac-stream-rate` | `2bf31fc4b8dbaa87dab75a2387166f27805be162` | Add isolated setup for radio collector tools | Activity unknown | Not configured |
| `codex/small-tv-ap-http-ready` | `9c8a6747b2e448bdde3c0ff068d2f6b8df835369` | Characterize factory AP-only netif with retained STA credentials | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-ap-http-ready` |
| `codex/small-tv-ap-services` | `dc180f04df67afebe95051485f5b4ae7f62b6ba6` | Archive completed historical full regression without widening its scope | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-ap-services` |
| `codex/small-tv-browser-controls-verify` | `409f433344017a907dac67495e87f9206a35ceac` | test(small-tv): preserve F1 browser photo and Wi-Fi results | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-browser-controls-verify` |
| `codex/small-tv-browser-photo` | `21943e31206297b05dfaa19b7e38a583a80f8f92` | Verify real browser crop privacy and cold photo persistence | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-browser-photo` |
| `codex/small-tv-browser-wifi` | `2c28b998c996abcd4da12e1dd2e252970a19c301` | Verify browser Wi-Fi setup and cold station persistence | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-browser-wifi` |
| `codex/small-tv-bss-timer-range` | `1721ac918b39561851e58d587239deb8d3120af2` | Independently replay Wi-Fi timer correction evidence | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-bss-timer-range` |
| `codex/small-tv-debug-logging` | `670eb147e43d98f26843c4295f64f106b3454143` | Validate quiet Small TV boot from linked guest state | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-debug-logging` |
| `codex/small-tv-factory-audit` | `7ebe96846de910b57e866443d9463b818aec8431` | Reproduce inherited NVS record recovery defects | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-flash-full` | `4d7888165528650394b713fcd2787bee954a87ae` | Bind full report hashes to canonical Git bytes | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-flash-full` |
| `codex/small-tv-h10-ap-services` | `9696e43386b6d8b9bd5f60fa4774ad76c125c049` | Record interrupted H10 and preserve frozen evidence | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-h10-ap-services` |
| `codex/small-tv-h10-netif-roles` | `f0375b142d797b3ca102d48944faa7a0521d25df` | Freeze and launch full regression of Small TV role allocations | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-h10-uri` | `0fe92f1839451aec12f5d776cb0fa328a8ac5b5e` | Preserve SDK path dispatch for Small TV HTTP targets | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-h10-wifi` | `7f7dc110f51ff2021e7ec33b3e57186c029c6b46` | Merge verified Small TV Wi-Fi fallback correction | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-http-body-deadline` | `6c5360d42893353fb8077c4e6526902ffb6e1801` | Require concurrent-client regression evidence in full reports | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-http-body-deadline` |
| `codex/small-tv-improvement-plan` | `c23365db395327a2e0e50422a71b6500f242e6db` | docs(small-tv): link TCP attribution and live controls | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-improvement-plan` |
| `codex/small-tv-jpeg-headers` | `018a4b72df1b236c7467529597839b1d2dce920b` | Verify frozen workloads after separate display and network gates | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-jpeg-headers` |
| `codex/small-tv-jpeg-inputs` | `28bfa63881bb7fcd48248a5f619e1d6b4d0ba175` | Test Small TV photo HTTP persistence and interrupted uploads | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-jpeg-inputs` |
| `codex/small-tv-jpeg-library` | `b3fc801a033ca996253cf85b4332a045935bd19e` | test(small-tv): preserve exact integrity report bytes | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-jpeg-library` |
| `codex/small-tv-jpeg-selectors` | `c8e56f932df2bd6f84f2f51df0db91e882907199` | test(small-tv): record resumed detached B50D runs | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-jpeg-selectors` |
| `codex/small-tv-jpeg-uploads` | `cf13157569f20cbceb36533e22167ea0ad521b39` | Record host-forward repair and remaining acceptance work | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-jpeg-uploads` |
| `codex/small-tv-manual-ssid` | `c72b4b454df832b92937772187e10e9c45d877f5` | Distinguish manual Wi-Fi entry from a real SSID | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-manual-ssid` |
| `codex/small-tv-memory-retention` | `cdd3646f9f82ecc7a80879fac9d7a787b4c4d600` | test(small-tv): audit Wi-Fi timer dispatch and invalid IDs | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-netif-observer` | `53a3db108ce113572ebefec566f8dfb3174f6952` | Measure AP resource savings through real setup scans and HTTP | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-netif-observer` |
| `codex/small-tv-netif-roles` | `fe592a8bdf9cae494218956551bbc008d921fd97` | Preserve replaced runtime prefix and bind the new frozen soak | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-netif-roles` |
| `codex/small-tv-nvs-fixes` | `a3ebb45d0b05aefe36764ec6bb9cf044ec4e97bd` | Verify full NVS storage recovery and allocation failures | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-offline-clock` | `b10ccf4c4edaa4754e5966ebe48fd1933cf08612` | Skip ready Small TV startup waits | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-offline-clock` |
| `codex/small-tv-parity-20261103` | `244fa278186bd39fb16176b450c908e2dc80ee25` | Verify Small TV Wi-Fi station object lifetime | Small TV checkpoint; contained in main as of snapshot; Worktree present; activity unknown | `refs/remotes/origin/codex/small-tv-parity-20261103` |
| `codex/small-tv-photo-frames` | `aded56bfb4e70eaea524f439959ad64f855380e3` | Restart interrupted Small TV photo fades after theme initialization | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-photo-frames` |
| `codex/small-tv-photo-settings` | `459b93bd721418c6cad95bd293be751b4f884f0c` | Preserve photo instruction evidence bytes on Windows checkout | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-photo-settings` |
| `codex/small-tv-photo-upload-waits` | `de3e9dddd2caf94c5296975e2c2c9b63bd9f3f86` | Remove redundant Small TV photo upload waits | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-port-assistant` | `6b10c2006165b1292523d65f1b3cabf790db59f0` | Finish RISC-V control-flow review reports and CLI | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-port-assistant` |
| `codex/small-tv-reset-display` | `6d8816d901c37a673aba595df95576dcdfc4f3ed` | test(small-tv): record completed 0592 reset subsystem suite | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-reset-display` |
| `codex/small-tv-rssi-label` | `2e85ab8d87c5d1da4812e90f36d2ae8d68eda441` | Detect silent resets during Small TV memory soak | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-rssi-label` |
| `codex/small-tv-runtime-analysis` | `91aa21637cf27480f5cb4b1f629eabae14aff2d4` | Merge verified Small TV Wi-Fi and runtime follow-ups | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-analysis` |
| `codex/small-tv-runtime-launch` | `31cced9464d9e51730d40bfe2327b92608661db9` | Record detached Small TV soak start with verified process identities | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-launch` |
| `codex/small-tv-runtime-observer` | `a3707eb5069897d3d03b579ea41fed23d7266f38` | Support bounded long-run memory observation and Wi-Fi outages | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-observer` |
| `codex/small-tv-runtime-supervision` | `bc9aff584ab0975ae4aada0b0de5c924424a546e` | Preserve failed reset capture and live H10 checkpoint | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-supervision` |
| `codex/small-tv-runtime-supervisor` | `8ab53a2702599ff9a368618ebf733dfd3b940445` | Supervise Small TV soak worker and UART guard processes | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-supervisor` |
| `codex/small-tv-runtime-weather` | `ae148583049faee344e778c0fa49cd1252545b7d` | Verify parsed weather refreshes during Small TV runtime soak | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-runtime-weather` |
| `codex/small-tv-setup-redirect` | `10557472dcd659b324f961382e6b62b81be9671b` | Restore factory blank-page target after Wi-Fi setup | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-setup-redirect` |
| `codex/small-tv-storage-fixes` | `a2732f83e748f43ec1070417a1dec4889effee91` | Trace Wi-Fi producers and expose conditional BSS timer overflow | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-storage-fixes` |
| `codex/small-tv-timer-bounds` | `d0c82d1272d98cc35886f76828c39add89f6870b` | test(small-tv): record normal preflight and diagnostic run ownership | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-uri-dispatch` | `0fe92f1839451aec12f5d776cb0fa328a8ac5b5e` | Preserve SDK path dispatch for Small TV HTTP targets | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `codex/small-tv-wifi-fallback` | `27f1b23e76a7d54047aa3bb5cc3e4ea779974377` | Preserve station mode until Wi-Fi retries fail | Small TV checkpoint; contained in main as of snapshot | `refs/remotes/origin/codex/small-tv-wifi-fallback` |
| `codex/sort-playlist-by-site` | `27b130b5ad1d700ac4c7a0f286f5a33ec252f582` | Sort playlists by source and station | Activity unknown | Not configured |
| `codex/stereo-vu` | `9702c9617c4f67c88fc5d0647e7da3f5e86f7bf1` | Show independent stereo VU levels | Activity unknown | Not configured |
| `codex/tls-memory-optimization` | `30f0976f9443de074eb303bc388d7f0cd64e0973` | Record TLS memory optimization results | Activity unknown | Not configured |
| `codex/trim-wifi-ssid` | `5825650d715a107743676225655e5c2f24f9d960` | Warn about edge spaces in Wi-Fi SSIDs | Activity unknown | Not configured |
| `codex/update-root-playlist` | `53892462d80dc3bc842968f77a82b57ba48907a2` | Regroup root radio playlists | Activity unknown | Not configured |
| `codex/upgrade-101-playlist` | `3d5c468cf693eeab03c0cb07d62cfd120a5de8ce` | Upgrade 101.ru playlist channels | Activity unknown | Not configured |
| `codex/web-static-workers` | `3d29972eaffbc5e783ed4193d7b63e97809da515` | Serve ESP32-C3 WebUI assets asynchronously | Activity unknown | Not configured |
| `codex/webui-cache-control` | `103c6676d76ddf555f8f9af12684a1182cdffaa1` | Bust WebUI cache with content hash | Activity unknown | Not configured |
| `codex/webui-destructive-tests` | `48c4be5e117e5cad8ab543c8bbac0d30c614aa7a` | Test destructive WebUI confirmations | Activity unknown | Not configured |
| `codex/webui-navigation-cache` | `a79b79d07128c243391b32fbdc775f3350665ff8` | Preserve WebUI revision across navigation | Activity unknown | Not configured |
| `codex/wifi-client-retries` | `c831def572d97edd264697cb293e7caf7605d92d` | Retry saved Wi-Fi networks before starting AP | Activity unknown | Not configured |
| `feat/mp3-decoder-select` | `a0c55f4ca8ea934f4aaab37c79ed26a044c332a9` | Clear stale PDM DMA audio on underrun | Activity unknown | Not configured |
| `fix/pdm-driver-conflict` | `a07b28f4696bdb1a20f774137e19f11f9285f1a1` | Silence PDM output until playback starts | Activity unknown | Not configured |
| `main` | `3e880b314851e6e08fe8fbfdcb38882300a8eec8` | Merge all Small TV development into main | Integration branch; includes all known Small TV work; Worktree present; activity unknown | `refs/remotes/origin/main` |
| `port/qemu-wasm-c3` | `15442d3b32e3fa65c6e53229507d6ca71e1b1c4e` | Preserve the WebUI host port for proxied radio controls | Activity unknown; Worktree present; activity unknown | Not configured |
| `smart-tv` | `9124ecbe60e1c3e775bb29fcf578278e9c6ffb4c` | Document smart-tv integration and archived worktree cleanup | Small TV checkpoint; contained in main as of snapshot; Worktree present; activity unknown | `refs/remotes/origin/smart-tv` |

## Remote-tracking refs

Names are relative to `refs/remotes/`. Upstream is local configuration, not proof of publication.

| Branch / ref | Tip commit | Purpose clue from tip metadata | Known context / checkout | Upstream ref |
| --- | --- | --- | --- | --- |
| `origin/HEAD` | `b2495e9d94784736c27f8b5008d9f184d947f7aa` | Record completed color magic-eye integration | Symbolic alias to `refs/remotes/origin/main` | Not configured |
| `origin/codex/aac-storage18` | `6c21c8a96388cad611e72bff0d6e905c5ba12e1c` | Record physical RX packet pool sizing measurements | Activity unknown | Not configured |
| `origin/codex/aac-symbolic-offsets` | `f23532356a4ebb93617388f8a976eb432fcf5d94` | Name verified AAC core and bitstream fields in decompilation | Activity unknown | Not configured |
| `origin/codex/c3-codec-optimization-review-20261023` | `123490a13267d659342bfcee20dbc9afeff6320e` | docs(esp32c3): prioritize codec optimization experiments | Activity unknown | Not configured |
| `origin/codex/cleanup-preserve-local-work` | `3f68047fbbf2adb4865e8b6cae8be07b81cd0db1` | Archive Small TV ESP32-C2 flash backup | Activity unknown | Not configured |
| `origin/codex/core-task-isolation` | `0582b578dca7075686a3153dba6968d239d0f00b` | Archive DAC firmware 0.9.722 | Activity unknown | Not configured |
| `origin/codex/cyd-espressif-vorbis` | `d40fc753b7b1b736ed02e986bdc374f1686f0eb2` | Qualify CYD WS and WSS backpressure in QEMU | Activity unknown | Not configured |
| `origin/codex/cyd-sd-playback` | `b83e3b119fc8a3334cbd78d2b8a5a0b87541645d` | Document and test CYD SD playback | Activity unknown | Not configured |
| `origin/codex/esp-idf-native` | `782c2973cc2542e6a960f5d826bf152f99c2ae93` | Add x16 oversampling to legacy DAC | Activity unknown | Not configured |
| `origin/codex/esp32-cyd-c3-review` | `fffe2bed519e33236b106283a840adecd784067e` | test: preserve ESP32 and C3 arithmetic qualification | Activity unknown | Not configured |
| `origin/codex/esp32c3-deep-sleep-clock` | `2e4e72111dbe9cde7562135cc329142035f2b595` | Save ESP32-C3 deep-sleep clock development firmware | Activity unknown | Not configured |
| `origin/codex/esp32c3-idf-upgrade` | `bb1928323648094e8048e7d7c95a2f67b74d7039` | test(esp32c3): retain focused AAC-LC repeat evidence | Activity unknown | Not configured |
| `origin/codex/esp32c3-memory-stability` | `ec0611e9e3eabedadc34b1eedf35f949421f4b7f` | Stabilize mixed-codec transitions on ESP32-C3 | Activity unknown | Not configured |
| `origin/codex/esp32c3-oled-usb-reset-skill` | `e012c52a17d7526ea611f8c68c7af4d5886a8e70` | Add ESP32-C3 OLED USB reset skill | Activity unknown | Not configured |
| `origin/codex/esp32c3-qemu-profile` | `e0f86c32c4c7aec64fa5602e34ede4584a33e0dc` | Use emulated SSD1306 over I2C in QEMU | Activity unknown | Not configured |
| `origin/codex/esp32c3-rtc-crystal` | `4f1626f6e2714a88ffebcb0bb296ad5e19ee8259` | Record user confirmation of the OLED clock font | Activity unknown | Not configured |
| `origin/codex/esp32c3-stereo-pdm` | `0f22b04208653a3676a47b3975bce0c643554760` | Add self-contained ESP32-C3 build setup | Activity unknown | Not configured |
| `origin/codex/esp32c3-stream-format` | `6b3ab6ee5a5b737ee7eb0a2ca9627e12d8308034` | Measure dynamic TLS buffers on ESP32-C3 radio and OTA | Activity unknown | Not configured |
| `origin/codex/esp8266-native-port` | `4f282e755c2612fcbcd06cae2979c6cd70c91c56` | Keep ESP8266 I2S DMA active between streams | Activity unknown | Not configured |
| `origin/codex/esp8266-opus-asm` | `80375a6453409e81e88aad621a0b38140c038849` | Validate uniform N4 lookup in QEMU and record next experiment | Activity unknown | Not configured |
| `origin/codex/esp8266-stage-profile` | `10d1a82986092111517d8f110b904596f211cf04` | Archive verified ESP8266 production firmware | Activity unknown | Not configured |
| `origin/codex/esp8266audio-webradio` | `8b600bcf22c319afdf25f5b99fc5284cf8fed3fb` | docs: save physical RCPDM Simple unroll4 speed results and images | Activity unknown | Not configured |
| `origin/codex/pdm-48k-upsampling` | `a3fe987256c2edae77104061700dd2b74ed1aac7` | Serialize WebSocket client broadcasts | Activity unknown | Not configured |
| `origin/codex/reset-normalizer-on-station-change` | `9dd8363a452e1ededed916333cf90e3adb9ce0d1` | Document ESP32-C3 task scheduling | Activity unknown | Not configured |
| `origin/codex/small-tv-ap-http-ready` | `9c8a6747b2e448bdde3c0ff068d2f6b8df835369` | Characterize factory AP-only netif with retained STA credentials | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-ap-services` | `dc180f04df67afebe95051485f5b4ae7f62b6ba6` | Archive completed historical full regression without widening its scope | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-browser-controls-verify` | `409f433344017a907dac67495e87f9206a35ceac` | test(small-tv): preserve F1 browser photo and Wi-Fi results | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-browser-photo` | `21943e31206297b05dfaa19b7e38a583a80f8f92` | Verify real browser crop privacy and cold photo persistence | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-browser-wifi` | `2c28b998c996abcd4da12e1dd2e252970a19c301` | Verify browser Wi-Fi setup and cold station persistence | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-bss-timer-range` | `0d0320861b9d63d8d2ff28f2e3d23263b8e353f8` | Fix full-range Wi-Fi keep-alive timer intervals | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-debug-logging` | `670eb147e43d98f26843c4295f64f106b3454143` | Validate quiet Small TV boot from linked guest state | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-flash-full` | `4d7888165528650394b713fcd2787bee954a87ae` | Bind full report hashes to canonical Git bytes | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-h10-ap-services` | `9696e43386b6d8b9bd5f60fa4774ad76c125c049` | Record interrupted H10 and preserve frozen evidence | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-h10-uri` | `0fe92f1839451aec12f5d776cb0fa328a8ac5b5e` | Preserve SDK path dispatch for Small TV HTTP targets | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-h10-wifi` | `7f7dc110f51ff2021e7ec33b3e57186c029c6b46` | Merge verified Small TV Wi-Fi fallback correction | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-http-body-deadline` | `6c5360d42893353fb8077c4e6526902ffb6e1801` | Require concurrent-client regression evidence in full reports | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-improvement-plan` | `78d2de90641991e00323f2bb23a9a0835d045d43` | analysis(small-tv): resolve missing Wi-Fi SDK functions | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-jpeg-headers` | `018a4b72df1b236c7467529597839b1d2dce920b` | Verify frozen workloads after separate display and network gates | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-jpeg-inputs` | `28bfa63881bb7fcd48248a5f619e1d6b4d0ba175` | Test Small TV photo HTTP persistence and interrupted uploads | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-jpeg-library` | `b3fc801a033ca996253cf85b4332a045935bd19e` | test(small-tv): preserve exact integrity report bytes | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-jpeg-selectors` | `c8e56f932df2bd6f84f2f51df0db91e882907199` | test(small-tv): record resumed detached B50D runs | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-jpeg-uploads` | `cf13157569f20cbceb36533e22167ea0ad521b39` | Record host-forward repair and remaining acceptance work | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-manual-ssid` | `c72b4b454df832b92937772187e10e9c45d877f5` | Distinguish manual Wi-Fi entry from a real SSID | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-netif-observer` | `53a3db108ce113572ebefec566f8dfb3174f6952` | Measure AP resource savings through real setup scans and HTTP | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-netif-roles` | `fe592a8bdf9cae494218956551bbc008d921fd97` | Preserve replaced runtime prefix and bind the new frozen soak | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-offline-clock` | `b10ccf4c4edaa4754e5966ebe48fd1933cf08612` | Skip ready Small TV startup waits | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-parity-20261103` | `244fa278186bd39fb16176b450c908e2dc80ee25` | Verify Small TV Wi-Fi station object lifetime | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-photo-frames` | `aded56bfb4e70eaea524f439959ad64f855380e3` | Restart interrupted Small TV photo fades after theme initialization | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-photo-settings` | `459b93bd721418c6cad95bd293be751b4f884f0c` | Preserve photo instruction evidence bytes on Windows checkout | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-port-assistant` | `6b10c2006165b1292523d65f1b3cabf790db59f0` | Finish RISC-V control-flow review reports and CLI | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-reset-display` | `6d8816d901c37a673aba595df95576dcdfc4f3ed` | test(small-tv): record completed 0592 reset subsystem suite | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-rssi-label` | `2e85ab8d87c5d1da4812e90f36d2ae8d68eda441` | Detect silent resets during Small TV memory soak | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-analysis` | `e0d276ac8ad811ffedba6c09f570d68b9653b2a4` | Audit complete Small TV runtime journals and heap trends | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-launch` | `31cced9464d9e51730d40bfe2327b92608661db9` | Record detached Small TV soak start with verified process identities | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-observer` | `a3707eb5069897d3d03b579ea41fed23d7266f38` | Support bounded long-run memory observation and Wi-Fi outages | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-supervision` | `bc9aff584ab0975ae4aada0b0de5c924424a546e` | Preserve failed reset capture and live H10 checkpoint | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-supervisor` | `8ab53a2702599ff9a368618ebf733dfd3b940445` | Supervise Small TV soak worker and UART guard processes | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-runtime-weather` | `ae148583049faee344e778c0fa49cd1252545b7d` | Verify parsed weather refreshes during Small TV runtime soak | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-setup-redirect` | `10557472dcd659b324f961382e6b62b81be9671b` | Restore factory blank-page target after Wi-Fi setup | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-storage-fixes` | `c8e672cf06a81da1b87d2c497974d591ac9648a6` | Verify complete factory and current Wi-Fi TIM handlers | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-uri-dispatch` | `0fe92f1839451aec12f5d776cb0fa328a8ac5b5e` | Preserve SDK path dispatch for Small TV HTTP targets | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/codex/small-tv-wifi-fallback` | `27f1b23e76a7d54047aa3bb5cc3e4ea779974377` | Preserve station mode until Wi-Fi retries fail | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `origin/main` | `b2495e9d94784736c27f8b5008d9f184d947f7aa` | Record completed color magic-eye integration | Activity unknown | Not configured |
| `origin/smart-tv` | `9124ecbe60e1c3e775bb29fcf578278e9c6ffb4c` | Document smart-tv integration and archived worktree cleanup | Small TV checkpoint; contained in main as of snapshot | Not configured |
| `upstream/HEAD` | `2fd3e388d528756f7db666b2261326a6ff234dc7` | Merge branch 'new' | Symbolic alias to `refs/remotes/upstream/main` | Not configured |
| `upstream/main` | `2fd3e388d528756f7db666b2261326a6ff234dc7` | Merge branch 'new' | Activity unknown | Not configured |
| `upstream/new` | `596b5c4077960b963badedc6c11586077dbb6878` | Merge branch 'test_ESP32-audioI2S' into new | Activity unknown | Not configured |
