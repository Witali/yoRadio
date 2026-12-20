"""Prepare the tested CYD Winamp sketch in an isolated Arduino sketch folder."""

import argparse
import hashlib
from pathlib import Path
import shutil
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
SOURCE_SHA256 = "9c441fed574447fe0c98beca88166642fe689c98780859c2f89035638c39715e"

DRAW = """static uint16_t strip[winamp::width * 4];
void bgRect(int x, int y, int w, int h) {
  const int channels = curTrack >= 0 && info.ok ? (info.mono ? 1 : 2) : 0;
  while (h > 0) {
    const int rows = h > 4 ? 4 : h;
    winamp::Panel panel(strip, x, y, w, rows);
    panel.draw(channels);
    panel.drawSliders(S.vol, S.bright, S.eq);
    tft.pushImage(x, y, w, rows, strip);
    y += rows;
    h -= rows;
  }
}

"""


def prepare(source: Path, folder: Path) -> None:
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("This adapter requires the reviewed cyd_winamp.zip revision")
    with ZipFile(source) as archive:
        sketch = archive.read("cyd_winamp/cyd_winamp.ino").decode().replace("\r\n", "\n")
        setup = archive.read("cyd_winamp/User_Setup.h").decode().replace("\r\n", "\n")

    # TFT_eSPI includes <User_Setup.h>. The sketch directory takes precedence.
    setup = setup.replace("#define ILI9341_2_DRIVER", "#define ST7789_DRIVER")
    setup = setup.replace("//#define TFT_INVERSION_OFF", "#define TFT_INVERSION_OFF")
    sketch = sketch.replace('#include "bg.h"', '#include "winamp_panel.h"')
    sketch = sketch.replace("S.bright = 80;", "S.bright = winamp::defaultBrightness;")
    start = sketch.index("uint16_t lineBuf[")
    end = sketch.index("// 7-segment digit", start)
    sketch = sketch[:start] + DRAW + sketch[end:]
    start = sketch.index("const int EQ_CX[")
    end = sketch.index("\n", start)
    sketch = sketch[:start] + "const auto& EQ_CX = winamp::bands;" + sketch[end:]
    # The stock 6x8 font spills beyond the right edge at 240 pixels.
    start = sketch.index("  // mono / stereo indicator")
    end = sketch.index("\n}", start)
    sketch = sketch[:start] + "  bgRect(189, 32, 43, 8);" + sketch[end:]
    # Paint the rails and handles together in the strip buffer on every restore.
    start = sketch.index("void drawVol()")
    end = sketch.index("uint32_t posMs()", start)
    sketch = sketch[:start] + """void drawVol() { bgRect(94, 44, 58, 9); }
void drawBri() { bgRect(154, 44, 35, 9); }

""" + sketch[end:]
    start = sketch.index("void drawEqSlider(int i)")
    end = sketch.index("String toast;", start)
    sketch = sketch[:start] + """void drawEqSlider(int i) {
  bgRect(EQ_CX[i] - 6, 114, 13, 52);
}
""" + sketch[end:]
    start = sketch.index("  fillR(", sketch.index("void drawEqCurve()"))
    end = sketch.index("    tft.setTextFont", start)
    sketch = sketch[:start] + """  if (millis() < toastUntil) {
    fillR(77, 103, 95, 11, C_BLACK);
""" + sketch[end:]
    start = sketch.index("  int px = 0, py = 0;", start)
    end = sketch.index("\n}", start)
    sketch = sketch[:start] + "  bgRect(77, 103, 95, 11);" + sketch[end:]
    sketch = sketch.replace("drawKbps(); drawVol(); drawBri(); drawSeek(); drawEqAll();",
                            "drawKbps(); drawSeek(); drawLeds();")
    # Align the two live LEDs with their labels inside the button faces.
    sketch = sketch.replace("led(147, 70,", "led(147, 72,")
    sketch = sketch.replace("led(188, 70,", "led(188, 72,")
    sketch = "// CYD2USB variant. The following comment describes the upstream sketch.\n" + sketch

    folder.mkdir(exist_ok=True, parents=True)
    (folder / "cyd_winamp.ino").write_text(sketch, encoding="utf-8", newline="\n")
    (folder / "User_Setup.h").write_text(setup, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).with_name("winamp_panel.h"), folder / "winamp_panel.h")
    shutil.copyfile(ROOT / "yoRadio/partitions.csv", folder / "partitions.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    target = ROOT / ".build/cyd-winamp/cyd_winamp"
    prepare(args.archive, target)
    print(target)
