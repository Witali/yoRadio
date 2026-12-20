# CYD Winamp panel experiment

This build plays local MP3 files on the two-USB ESP32-2432S028. It uses
the ST7789 in portrait orientation, XPT2046 touch and the mono DAC on
GPIO26. Installing it would replace the yoRadio application. The player
has no network radio, WebUI or OTA service.

`winamp_panel.h` draws a dithered gradient, beveled controls, 3×5 labels
and variable-width title lettering. It writes to a caller-owned RGB565
buffer. The adapter renders four rows at a time (1,920 bytes) and repaints just the
requested rectangle for changing controls. The archive's `bg.h` and
`mkbg.py` are unnecessary. The original player handles audio, EQ, file
scanning, gestures and dynamic graphics. The adapter also fits the mono
and stereo labels into the available width.

`Panel::drawSliders` overlays the controls in the same buffer before each
transfer. Volume, preamp and EQ tracks change from green through yellow
to red across their entire length. The EQ curve uses the same colors.
The right slider keeps a green track and controls brightness on this
mono player. Its handle starts centered at 50% on a fresh configuration.
Saved brightness settings still take precedence.

## Build without connecting a board

Use Python 3.10 or later, Arduino CLI, ESP32 Arduino Core 3.3.8, TFT_eSPI
2.5.43 and ESP8266Audio 2.4.1. Run these commands from the repository
root, replacing the archive and library paths with local copies.

```powershell
python tools/cyd_winamp/prepare.py path/to/cyd_winamp.zip
arduino-cli compile --fqbn 'esp32:esp32:esp32:FlashMode=qio,FlashFreq=80,FlashSize=4M,PartitionScheme=min_spiffs,PSRAM=disabled' --library path/to/TFT_eSPI --library path/to/ESP8266Audio --build-path .build/cyd-winamp/out .build/cyd-winamp/cyd_winamp
```

The adapter pins the reviewed ZIP by SHA-256 because it replaces specific
source sections. It writes only the generated sketch directory. Check
the compiler dependency file for `ST7789_Init.h` and the generated
`User_Setup.h`. The sketch directory comes first in this toolchain.
The CYD2USB profile uses `TFT_INVERSION_OFF` to match this repository's
ST7789 configuration. The copied `yoRadio/partitions.csv` sets the
actual app slot limit to 0x1B0000 bytes, independent of the larger
maximum displayed by the CLI for the menu selection.

## Check the renderer

```sh
g++ -std=c++11 -Wall -Wextra -Werror tools/cyd_winamp/test_panel.cpp -o .build/test-panel
.build/test-panel
```

The test compares a full frame against four-row strips and all partial
restores, including the EQ bars and the playlist scrollbar, for stopped,
mono and stereo states. It checks the centering of all six transport
icons and the mirrored shapes of the previous and next icons. It also
checks the default handle position, horizontal track colors and all
25 gain settings on each EQ slider.

## Reuse in yoRadio

The renderer has no TFT_eSPI dependency. A yoRadio display page could
pass its output to `dsp.drawRGBBitmap`, switch to portrait only for that
page and rotate touch coordinates accordingly. The existing player
commands can handle station selection and volume. The list would use
station names or SD tracks. Seeking belongs to seekable files.
yoRadio's current tone controls are bass, middle and treble. Ten
independently adjustable bands would require changes to the audio path.
