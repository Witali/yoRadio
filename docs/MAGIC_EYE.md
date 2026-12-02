# Magic eye / 6E5C audio visualization

An optional color visualization follows decoded audio. It is off at runtime by
default and can be enabled later from the WebUI. The lower dark sector closes
as the signal grows; at levels 93–100% the two sides overlap and the central
sector becomes brighter. This upper-range effect represents tube overdrive;
it is a visualization threshold, not a digital-clipping detector.

![Synthetic levels 0, 50 and 100 percent](magic-eye-preview.png)

The original standalone design is preserved unchanged in
`reference/6E5C_magic_eye_128x128_v7.html` (SHA256
`abf9397673c3f09e09f1426e14711635aed7af9e78a96bb95af0e181f1221038`).
Its slider and sine demo are references only. Firmware uses audio and extends
the original 104°→8° shadow to 104°→−8° to provide bright overlap.

## Enable and build

| Firmware | Enable | Rendering |
| --- | --- | --- |
| Arduino yoRadio, supported color TFT | Settings → screen → **Magic eye (6E5C)** | Centered square, 32..128 pixels |
| Native ESP32 CYD | Open `/api/native/visualizer` on the radio | 128×128 centered on 320×240 TFT |

Monochrome and grayscale displays, including the 72×40 ESP32-C3 OLED, exclude
the entire visualization from the build. They have no renderer, eye meter,
frame state or enabled UI control. Character LCDs and dummy/Nextion-only
output are excluded too. The existing native ESP8266 implementation is unchanged.

Arduino selects color displays in `magic_eye_build.h`. Set
`YORADIO_MAGIC_EYE=0` in `myoptions.h` to omit the feature even on a color TFT.
The VS1053 path additionally requires its existing VU-supporting patch to enable
the runtime setting. Native builds use `CONFIG_YORADIO_MAGIC_EYE`; Kconfig
restricts it to the ESP32 color target, so it is absent on ESP32-C3. Turning it
off omits the renderer and NVS/peak collector, leaving only inline no-op hooks.

The shared WebUI capability field is `mecap`, current value `me`, and WebSocket
command `magiceye=0` or `magiceye=1`. Native CYD exposes `magic_eye` and
`magic_eye_supported` on `GET /api/native/settings`; use
`POST /api/native/settings?magic_eye=1` to enable it. Native CYD currently has
status bands rather than the complete Arduino player UI; the eye uses their
central region. Update the supplied SPIFFS/WebUI assets along with firmware
to obtain the new Arduino checkbox.

The visualization replaces the player area during playback. Stop, dialogs,
screen power and existing screen savers retain priority; the normal player
returns when visualization is disabled or playback stops.

## Audio, persistence and memory

Native CYD collects the strongest decoded PCM16 peak between frames,
independently of the audio LED. Attack is immediate, release is approximately
350 ms, and an integer square root maps amplitude to a useful visual range.
Arduino reuses its existing audio VU estimator, including VS1053 support.
The display therefore follows signal level, not necessarily final output gain.
Unsupported PCM formats are ignored. No synthetic waveform runs in firmware.

Native CYD persists one `display/magic_eye` NVS key. It publishes a changed
value only after a successful NVS commit and defaults to off when absent.
Arduino appends one Boolean and migrates configuration version 13 to 14,
initializing it to false while preserving existing field positions. The shared
configuration layout retains this compatibility field on monochrome builds,
but no visualizer code or state is compiled there.

The renderer allocates no heap and uses no floating point or trigonometry in
the pixel loop. Geometry compares squared distances; a 202-byte signed tangent
table supplies the sector angle. RGB565 gradients and glass highlights
approximate the browser reference. Refresh is limited to 20 frames per second.
CYD reuses its DMA strips, while Arduino needs one row (at most 256 bytes on
the display task stack). When runtime-disabled, the native audio hook returns
before scanning PCM.

## Checks

Run `python tools/test_magic_eye.py --sanitize` with GCC on PATH; add
`--images <directory>` for PPM previews. Behavioral checks cover 97 sizes × 101
levels, monotonic closure, bright overlap, clipping/guard bytes, unaligned and
interleaved PCM including INT16_MIN, release to silence, NVS write failure,
default-off persistence and unsupported dimensions. A disabled build is linked
without any renderer/NVS implementation. WebUI checks run with
`node --test tests/magic-eye-webui.test.js`.

Firmware build results and hardware limitations are recorded separately in
`MAGIC_EYE_VALIDATION.md`. No hardware flashing is part of this change.
