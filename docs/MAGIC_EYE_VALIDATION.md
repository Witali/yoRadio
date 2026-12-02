# Magic-eye validation — 2026-12-02

Final implementation source: `5fc9b6a8df2559b14a869a4efb51145fdbe0a061`.

| Build | App bytes | Visualizer symbols |
| --- | ---: | --- |
| esp32-cyd2usb-magic-eye | 1354048 | present |
| esp32c3-oled-magic-eye-excluded | 1607536 | absent (verified in ELF) |
| esp32-st7789-internaldac-magic-eye | 1729440 | present |
| esp32c3-arduino-magic-eye-excluded | 1758656 | absent (verified in ELF) |

Native CYD was built with the existing pinned ESP-IDF 6.0.2 and
`CONFIG_YORADIO_MAGIC_EYE=y`. Native C3 used the repository's pinned IDF 6.1
revision; Kconfig excludes the color-only feature there. Arduino builds used
the existing 3.3.8 core, `-O3`, 4 MB flash and `min_spiffs`. The color Arduino
profile is the existing ST7789/internal-DAC `myoptions.h` wiring. The OLED
Arduino profile is `YORADIO_BOARD_ESP32C3_OLED_042=1`.

The source commit identifies the reviewed implementation. These are development
builds, not tagged releases. Binary hashes and sizes are in
`MAGIC_EYE_BUILD_MANIFEST.json`; each saved firmware directory also has a
manifest. Application/FS images are saved under `firmware/development/`.
ELF/debug files and local logs are excluded from the deliverable.

Checks passed:

- GCC host behavioral tests with undefined-behavior traps: 97 dimensions × 101
  levels, monotonic closure, brighter overlap, bounds/guard bytes, PCM16 edges,
  decay, default-off NVS/persistence write failure and unsupported dimensions.
- The disabled native interface links without renderer or NVS objects.
- ELF symbol checks show the renderer in both color builds and no
  `magic_eye_*` symbols in either OLED build.
- Preview images were inspected at 0%, 50% and 100%.
- Of 79 related WebUI/settings/audio tests, 78 passed. The existing test
  “Wi-Fi upload keeps all five rows and retry order” fails because it expects
  a direct upload call in the old source location. Its test and both native C3
  Wi-Fi/web sources are byte-for-byte unchanged by this task (verified against
  the task base). This unrelated failure was not hidden or rewritten.

An exploratory run of the much larger archive suite was stopped after 435
reported cases during implementation. It reported additional frozen-source
and snapshot assertion failures; those results are not claimed to be a final
or successful full-suite run. The configuration version
test was made forward-compatible with version 14 while retaining its original
audio-buffer migration requirement.

No physical board was flashed, reset or measured. QEMU audio/display behavior
was not exercised for this change. Frame cadence is the configured 50 ms limit,
not a measured hardware performance claim.

For Arduino WebUI, upload the changed `options.html.gz` and `script.js.gz`
through the existing Web Board UI. Saved SPIFFS images contain the repository's
default assets, not a backup of a user's radio settings.
