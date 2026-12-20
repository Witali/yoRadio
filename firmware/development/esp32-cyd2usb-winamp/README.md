# CYD2USB standalone MP3 player

This application image is for the 4 MiB, two-USB ESP32-2432S028 with
ST7789, XPT2046 and DAC2 on GPIO26. It runs the SD player from the
supplied archive with the [procedural panel](../../../tools/cyd_winamp/README.md).
It does not include the yoRadio network services. No board was flashed.

| Build detail | Value |
| --- | --- |
| Adapter and renderer | `0b54506d2` |
| Application | 620,112 bytes |
| SHA-256 | `5bc6814927db7d15613fbaa61c4f2bb6c0a1bb1cc35e8aa4898b5925221d5cc5` |
| Partition table | Identical to the Arduino yoRadio build, 1,769,472 bytes per slot |
| Static RAM reported by the CLI | 29,708 bytes |
| Background scratch buffer | 1,920 bytes |

The archive's original ILI9341 build with a bitmap used 769,504 bytes
of flash and 35,468 bytes of static RAM. The difference includes the
change of display driver and the smaller channel labels.

## Emulator check

The local QEMU test used the merged image with blank NVS. The application
bytes were checked against `app.bin`. A local emulator build applied MADCTL
to the full portrait panel, kept the simulated backlight on, corrected
the SD CMD58 idle response after initialization and supplied scripted
XPT2046 samples on the GPIO pins. These changes exist only in the test
emulator. The stock model did not display a usable frame.

The 48-second test had one boot and no observed panic or restart.
The player accepted three calibration points and a Play tap. It read
two synthetic eight-second MP3s from a 16 MiB FAT16 image. The captured
mono DAC output contained the stereo file's 440 Hz tone followed by the
mono file's 880 Hz tone. This checks playback and track changes, without
establishing audio fidelity, physical touch accuracy or PWM brightness.

A second 45-second QEMU run exercised the Rock preset, all eleven EQ
sliders, volume and brightness. The right track stayed green at both
ends and had 11 lit pixels on each side of its handle at the 50% default.
The volume and EQ tracks changed color along their full length.

![Emulated player during stereo playback at twice native size](qemu.png)
