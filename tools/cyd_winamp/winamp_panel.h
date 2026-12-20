#pragma once

#include <stdint.h>
#include <string.h>

// Draw a tightly packed RGB565 rectangle in the 240x320 portrait layout.
// Both full-width strips and small slider restores use the same geometry.
namespace winamp {

constexpr int width = 240, height = 320;
constexpr int bands[] = {24, 74, 89, 105, 120, 136, 152, 168, 183, 199, 215};
constexpr int defaultBrightness = 50;

// The whole rail changes hue, with yellow at half volume or 0 dB.
inline uint16_t levelColor(int percent) {
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
    const int red = percent < 50 ? 4 + (27 * percent + 25) / 50 : 31;
    const int green = percent <= 50 ? 55 : 55 - (percent - 50);
    return (red << 11) | (green << 5) | 3;
}

class Panel {
    uint16_t *pixels;
    int left, top, stride, bottom;
    enum : uint16_t {
        ink = 0x10A3, shadow = 0x18C5, edge = 0x528D, face = 0x31AA,
        silver = 0xC65A, white = 0xE77E, dark = 0x39E9,
        brass = 0xA4AC, gold = 0xEF35, muted = 0x4229
    };

    void rect(int x, int y, int w, int h, uint16_t color) {
        if (y >= bottom || y + h <= top || x >= left + stride || x + w <= left) return;
        int end = y + h < bottom ? y + h : bottom;
        int right = x + w < left + stride ? x + w : left + stride;
        if (x < left) x = left;
        if (y < top) y = top;
        for (; y < end; ++y) {
            uint16_t *dst = pixels + (y - top) * stride + (x - left);
            for (int i = x; i < right; ++i) *dst++ = color;
        }
    }

    void bevel(int x, int y, int w, int h, uint16_t light, uint16_t shade) {
        rect(x, y, w - 1, 1, light);
        rect(x, y + 1, 1, h - 2, light);
        rect(x + w - 1, y, 1, h - 1, shade);
        rect(x, y + h - 1, w, 1, shade);
    }

    // Five octal digits encode five rows of three pixels each.
    void text(int x, int y, const char *s, uint16_t color) {
        if (y >= bottom || y + 5 <= top) return;
        static const uint16_t latin[] = {
            025755,065656,034443,065556,074647,074644,034553,055755,072227,
            011152,055655,044447,057755,057775,025552,065644,025573,065655,
            034216,072222,055557,055552,055775,055255,055222,071247
        };
        static const uint16_t digits[] = {
            075557,026227,061247,061216,055711,074616,034652,071222,025252,025316
        };
        for (; *s; ++s, x += 4) {
            uint16_t glyph = 0;
            if (*s >= 'A' && *s <= 'Z') glyph = latin[*s - 'A'];
            if (*s >= '0' && *s <= '9') glyph = digits[*s - '0'];
            if (*s == '+') glyph = 002720;
            if (*s == '-') glyph = 000700;
            for (int j = 0; j < 15; ++j)
                if (glyph & (1 << (14 - j))) rect(x + j % 3, y + j / 3, 1, 1, color);
        }
    }

    void button(int x, int y, int w, int h) {
        rect(x, y, w, h, silver);
        rect(x + 1, y + h / 2, w - 2, h / 2, 0xB5D9);
        bevel(x, y, w, h, white, ink);
        bevel(x + 1, y + 1, w - 2, h - 2, 0xD6DC, 0x738F);
    }

    // Variable-width five-row capitals for the two short title bars.
    void caption(int x, int y, const char *s) {
        struct Letter { char ch; uint8_t width, row[5]; };
        static const Letter letters[] = {
            {'W',7,{0x63,0x6B,0x6B,0x3E,0x36}}, {'I',2,{3,3,3,3,3}},
            {'N',5,{0x19,0x1D,0x17,0x13,0x11}}, {'A',5,{14,27,31,27,27}},
            {'M',5,{17,27,31,21,17}},           {'P',5,{30,27,30,24,24}},
            {'E',4,{15,12,14,12,15}},           {'Q',5,{14,27,27,29,15}},
            {'U',4,{9,9,9,9,6}},                {'L',4,{12,12,12,12,15}},
            {'Z',4,{15,3,6,12,15}},             {'R',5,{30,27,30,26,27}}
        };
        if (y >= bottom || y + 5 <= top) return;
        for (; *s; ++s) {
            if (*s == ' ') { x += 2; continue; }
            for (const auto &letter : letters) {
                if (letter.ch != *s) continue;
                for (int row = 0; row < 5; ++row)
                    for (int col = 0; col < letter.width; ++col)
                        if (letter.row[row] & (1 << (letter.width - 1 - col)))
                            rect(x + col, y + row, 1, 1, row == 4 ? 0xB59A : white);
                x += letter.width + 1;
                break;
            }
        }
    }

    void rail(int x, int y, int w) {
        rect(x - 1, y - 1, w + 2, 6, 0x1082);
        rect(x, y, w, 1, 0xFFFC);
        rect(x, y + 1, w, 1, 0x7B6A);
        rect(x, y + 2, w, 1, 0xC5D1);
        rect(x, y + 3, w, 1, brass);
    }

    void titleBar(int y, bool main) {
        if (y >= bottom || y + 10 <= top) return;
        rect(2, y + 1, 236, 9, ink);
        int barY = y + (main ? 4 : 3);
        if (main) {
            // The menu mark forms two opposing peaks across a horizontal line.
            rect(4, y + 5, 9, 1, brass);
            for (int i = 0; i < 3; ++i) {
                rect(4 + i, y + 5 - i, 1, 1, 0xD60F);
                rect(11 - i, y + 6 + i, 1, 1, brass);
            }
            rect(7, y + 3, 1, 3, gold);
            rect(8, y + 5, 1, 3, 0xD60F);
            rail(17, barY, 82);
            rail(142, barY, 69);
            // The minimize button has a warm bevel, a one-pixel dash and a cool shadow.
            static const uint16_t rim[]  = {0x3187, 0x4A29, 0x528A, 0x8C51, 0x94F4, 0x31C9};
            static const uint16_t core[] = {0x39E8, 0x5288, 0x6B29, 0xB5B4, 0xE75B, 0x636F};
            rect(213, barY, 8, 4, 0x39C8);
            for (int i = 0; i < 6; ++i) {
                rect(214, barY - 1 + i, 6, 1, rim[i]);
                rect(215, barY - 1 + i, 4, 1, core[i]);
            }
        } else {
            rail(6, barY, 72);
            rail(169, barY, 51);
        }
        rect(main ? 100 : 80, barY - 1, main ? 41 : 87, 7, 0x2949);
        caption(main ? 103 : 83, barY, main ? "WINAMP" : "WINAMP EQUALIZER");
        rect(223, barY - 1, 6, 5, 0x4228);
        rect(224, barY - 1, 4, 1, 0xC639);
        rect(223, barY, 6, 1, 0x9CD4);
        rect(231, barY - 1, 7, 6, 0x2965);
        for (int i = 0; i < 5; ++i) {
            rect(232 + i, barY - 1 + i, 1, 1, 0xEED6);
            rect(236 - i, barY - 1 + i, 1, 1, 0xEED6);
        }
    }

    void panel(int y, int h) {
        // Anchor the dither to the screen so partial repaints stay seamless.
        static const uint8_t dither[2][2] = {{0, 4}, {6, 2}};
        const int start = top > y ? top : y;
        const int end = bottom < y + h ? bottom : y + h;
        for (int x = left; x < left + stride; ++x) {
            const int distance = x < 132 ? 132 - x : x - 132;
            const int light = 32 - distance * 32 / 132;
            for (int row = start; row < end; ++row) {
                const int t = dither[row & 1][x & 1];
                const int r = 3 + (light + t) / 8;
                const int g = 6 + (light * 2 + t) / 8;
                const int b = 5 + (light * 3 + t * 2) / 16;
                pixels[(row - top) * stride + x - left] = (r << 11) | (g << 5) | b;
            }
        }
        bevel(0, y, width, h, edge, 0);
        bevel(2, y + 1, 236, h - 3, ink, edge);
        titleBar(y, y == 0);
        bevel(4, y + 10, 232, h - 13, ink, edge);
        rect(6, y + 11, 228, 1, edge);
        if (y == 0) rect(6, y + h - 5, 228, 1, ink);
    }

    enum : uint16_t { cut = 0x5B6F, inset = 0x9D36, glint = 0xEFBF };

    void key(int x, int y, int h) {
        rect(x + 1, y + 1, 18, h - 2, 0xC65B);
        bevel(x + 1, y + 1, 18, h - 2, 0xE75D, 0x9495);
        bevel(x + 2, y + 2, 16, h - 4, 0xDEFE, 0xB5F9);
        rect(x + 2, y + h - 1, 17, 1, 0x4A8C);
        rect(x + 19, y + 2, 1, h - 3, 0x420B);
    }

    void engravedBar(int x, int y, int w, int h) {
        rect(x + 1, y + 1, w, h, glint);
        rect(x, y, w, h, inset);
        rect(x, y, 1, h, cut);
        rect(x, y, w, 1, cut);
    }

    void triangle(int x, int y, bool leftward) {
        for (int i = 0; i < 8; ++i) {
            int w = 2 * (i < 4 ? i + 1 : 8 - i);
            int start = leftward ? x + 8 - w : x;
            rect(start, y + i, w, 1, inset);
            if (!leftward || i < 4) rect(start, y + i, leftward ? 2 : 1, 1, cut);
            if (!leftward && i < 4) rect(start + w - 2, y + i, 2, 1, cut);
            rect(start + w, y + i, !leftward && i >= 4 ? 2 : 1, 1, glint);
            if (leftward && i >= 4) rect(start, y + i + 1, 2, 1, glint);
        }
    }

    void transport() {
        // Measure from the centre lines between pixels on the even-sized keys.
        constexpr int x = 13, y = 66, w = 20, h = 14;
        constexpr int cx = x + w / 2, cy = y + h / 2, iconY = cy - 4;
        for (int i = 0; i < 5; ++i) key(x + w * i, y, h);
        engravedBar(cx - 6, iconY, 2, 8);
        triangle(cx - 2, iconY, true);
        triangle(cx + w - 4, iconY, false);
        engravedBar(cx + 2 * w - 5, iconY, 3, 8);
        engravedBar(cx + 2 * w + 2, iconY, 3, 8);
        engravedBar(cx + 3 * w - 4, iconY, 8, 8);
        triangle(cx + 4 * w - 6, iconY, false);
        engravedBar(cx + 4 * w + 4, iconY, 2, 8);

        constexpr int eject = 128;
        key(eject - w / 2, cy - 6, 12);
        for (int i = 1; i <= 5; ++i) {
            rect(eject - i, iconY + i - 1, 2 * i, 1, inset);
            rect(eject - i, iconY + i - 1, 1, 1, cut);
            rect(eject + i - 1, iconY + i - 1, 1, 1, cut);
        }
        rect(eject - 5, iconY + 5, 10, 1, glint);
        engravedBar(eject - 5, iconY + 6, 10, 2);
    }

    void player(int channels) {
        panel(0, 89);
        rect(9, 16, 82, 35, 0);
        bevel(8, 15, 84, 37, ink, edge);
        for (int i = 0; i < 5; ++i) rect(12, 20 + i * 6, 3, 3, 0x1924);
        rect(96, 18, 137, 11, 0);
        bevel(95, 17, 139, 13, ink, edge);
        rect(97, 32, 14, 8, 0);
        rect(135, 32, 11, 8, 0);
        text(114, 34, "KBPS", silver);
        text(149, 34, "KHZ", silver);
        text(189, 33, "MONO", channels == 1 ? 0x07E0 : muted);
        text(209, 33, "STEREO", channels == 2 ? 0x07E0 : muted);
        button(190, 43, 20, 10);
        button(210, 43, 22, 10);
        text(199, 45, "EQ", dark);
        text(220, 45, "PL", dark);
        rect(15, 55, 217, 9, shadow);
        bevel(15, 55, 217, 9, ink, edge);
        if (bottom <= 66) return;
        transport();
        button(144, 68, 39, 11);
        text(153, 71, "SHUFFLE", dark);
        button(184, 68, 25, 11);
        rect(194, 71, 9, 1, dark);
        rect(194, 72, 1, 3, dark);
        rect(201, 70, 1, 3, dark);
        rect(196, 75, 9, 1, dark);
        rect(204, 72, 1, 3, dark);
        rect(197, 74, 1, 3, dark);
        // Silver diamond behind the two strokes of the lightning bolt.
        for (int i = 0; i < 6; ++i) {
            rect(224 - i, 68 + i, 2 + 2 * i, 1, silver);
            rect(224 - i, 79 - i, 2 + 2 * i, 1, 0x9495);
        }
        for (int i = 0; i < 6; ++i) {
            const int w = i < 2 ? 2 + 2 * i : 6;
            const int x = 231 - i - w;
            rect(x, 68 + i, w, 1, 0x6324);
            rect(219 + i, 79 - i, w, 1, 0x6324);
            if (w > 2) {
                rect(x + 1, 68 + i, w - 2, 1, 0xE5CF);
                rect(220 + i, 79 - i, w - 2, 1, 0xC469);
            }
        }
    }

    void equalizer() {
        panel(89, 85);
        button(11, 101, 23, 10);
        button(35, 101, 28, 10);
        button(189, 101, 39, 10);
        text(21, 103, "ON", dark);
        text(44, 103, "AUTO", dark);
        text(195, 103, "PRESETS", dark);
        rect(77, 103, 95, 11, 0);
        bevel(76, 102, 97, 13, ink, edge);
        for (int i = 0; i < 3; ++i) {
            const int y = 118 + i * 22;
            rect(13, y, 212, 1, 0x9494);
            rect(13, y + 1, 212, 1, shadow);
            rect(36, y - 2, 27, 5, face);
            text(40, y - 2, i == 0 ? "+12DB" : i == 1 ? "  0DB" : "-12DB", gold);
        }
        static const char *const names[] = {"PREAMP","70","180","320","600","1K","3K","6K","12K","14K","16K"};
        for (int i = 0; i < 11; ++i)
            text(bands[i] - 2 * int(strlen(names[i])), 166, names[i], silver);
    }

    static uint16_t dim(uint16_t color) {
        return (color & 0xF7DE) >> 1;
    }

    void horizontalSlider(int x, int w, int center, uint16_t color) {
        rect(x - 1, 45, w + 2, 7, ink);
        rect(x, 46, w, 5, dim(color));
        rect(x, 47, w, 3, color);
        button(center - 4, 44, 9, 9);
        for (int i = -2; i <= 2; i += 2) rect(center + i, 47, 1, 4, dark);
    }

    void eqSlider(int x, int db) {
        const int y = 140 - db * 20 / 12;
        const uint16_t color = levelColor((db + 12) * 100 / 24);
        rect(x - 3, 116, 7, 48, ink);
        rect(x - 2, 117, 5, 46, dim(color));
        rect(x - 1, 117, 3, 46, color);
        button(x - 4, y - 4, 9, 8);
        rect(x - 2, y - 1, 4, 1, dark);
        rect(x - 2, y + 1, 4, 1, dark);
    }

    void eqCurve(const int8_t *eq) {
        // The preamp affects every band equally, so the graph starts at band 1.
        for (int i = 0; i < 10; ++i) {
            const int x = 79 + i * 91 / 9;
            rect(x, 104, 1, 9, dark);
            if (!i) continue;
            const int prev = 79 + (i - 1) * 91 / 9;
            for (int j = prev; j <= x; ++j) {
                const int gain = (x - j) * eq[i] + (j - prev) * eq[i + 1];
                const int percent = 50 + gain * 50 / (12 * (x - prev));
                const int y = 112 - (percent * 8 + 50) / 100;
                rect(j, y, 1, 1, levelColor(percent));
            }
        }
    }

    void playlist() {
        rect(0, 174, 240, 146, face);
        bevel(0, 174, 240, 146, edge, ink);
        rect(3, 177, 234, 3, brass);
        rect(3, 177, 234, 1, gold);
        rect(83, 175, 74, 8, shadow);
        text(91, 176, "WINAMP PLAYLIST", silver);
        rect(5, 184, 227, 121, 0);
        bevel(4, 183, 229, 123, ink, edge);
        rect(233, 183, 6, 122, ink);
        static const char *const labels[] = {"ADD","REM","SEL","MISC"};
        for (int i = 0; i < 4; ++i) {
            button(3 + 13 * i, 308, i == 3 ? 18 : 13, 9);
            text(4 + 13 * i, 310, labels[i], dark);
        }
        rect(143, 308, 31, 9, 0);
        rect(177, 308, 40, 9, 0);
        text(182, 310, "PLAYLIST", 0x05A0);
        button(219, 308, 17, 9);
        text(224, 310, "PL", dark);
    }

public:
    Panel(uint16_t *buf, int x, int y, int w, int h)
        : pixels(buf), left(x), top(y), stride(w), bottom(y + h) {}

    void draw(int channels = 0) {
        if (top < 89) player(channels);
        if (top < 174 && bottom > 89) equalizer();
        if (bottom > 174) playlist();
    }

    void drawSliders(int volume, int brightness, const int8_t (&eq)[11]) {
        if (top < 53 && bottom > 44) {
            horizontalSlider(96, 54, 99 + volume * 48 / 100, levelColor(volume));
            // The balance-style control sets brightness (5..100) on the CYD.
            horizontalSlider(156, 31, 159 + ((brightness - 5) * 25 + 47) / 95, 0x2EA0);
        }
        if (top < 114 && bottom > 103) eqCurve(eq);
        if (top < 164 && bottom > 116) {
            for (int i = 0; i < 11; ++i)
                if (bands[i] + 4 >= left && bands[i] - 4 < left + stride)
                    eqSlider(bands[i], eq[i]);
        }
    }
};
} // namespace winamp
