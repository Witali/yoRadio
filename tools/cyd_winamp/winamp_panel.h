#pragma once

#include <stdint.h>
#include <string.h>

// Draw a tightly packed RGB565 rectangle in the 240x320 portrait layout.
// Both full-width strips and small slider restores use the same geometry.
namespace winamp {

constexpr int width = 240, height = 320;
constexpr int bands[] = {24, 74, 89, 105, 120, 136, 152, 168, 183, 199, 215};

class Panel {
    uint16_t *pixels;
    int left, top, stride, bottom;
    enum : uint16_t {
        ink = 0x10A3, shadow = 0x18C5, edge = 0x528D, face = 0x31AA,
        steel = 0x9D36, silver = 0xC65A, white = 0xE77E, dark = 0x39E9,
        brass = 0x9C6A, gold = 0xEF35, amber = 0xFCA0, muted = 0x4229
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
    void text(int x, int y, const char *s, uint16_t color, int scale = 1) {
        if (y >= bottom || y + 5 <= top) return;
        static const uint16_t latin[] = {
            025755,065656,034443,065556,074647,074644,034553,055755,072227,
            011152,055655,044447,057755,057775,025552,065644,025573,065655,
            034216,072222,055557,055552,055775,055255,055222,071247
        };
        static const uint16_t digits[] = {
            075557,026227,061247,061216,055711,074616,034652,071222,025252,025316
        };
        for (; *s; ++s, x += 4 * scale) {
            // Wide headings need distinct diagonals for W, N and M.
            if (scale == 2 && (*s == 'W' || *s == 'N' || *s == 'M')) {
                static const uint8_t shapes[][5] = {
                    {0x21, 0x33, 0x2D, 0x21, 0x21}, // M
                    {0x31, 0x39, 0x2D, 0x27, 0x23}, // N
                    {0x21, 0x21, 0x2D, 0x2D, 0x12}  // W
                };
                const auto &rows = shapes[*s == 'M' ? 0 : *s == 'N' ? 1 : 2];
                for (int j = 0; j < 5; ++j)
                    for (int i = 0; i < 6; ++i)
                        if (rows[j] & (32 >> i)) rect(x + i, y + j, 1, 1, color);
                continue;
            }
            uint16_t glyph = 0;
            if (*s >= 'A' && *s <= 'Z') glyph = latin[*s - 'A'];
            if (*s >= '0' && *s <= '9') glyph = digits[*s - '0'];
            if (*s == '+') glyph = 002720;
            if (*s == '-') glyph = 000700;
            for (int j = 0; j < 15; ++j)
                if (glyph & (1 << (14 - j))) rect(x + j % 3 * scale, y + j / 3, scale, 1, color);
        }
    }

    void button(int x, int y, int w, int h) {
        rect(x, y, w, h, silver);
        rect(x + 1, y + h / 2, w - 2, h / 2, 0xB5D9);
        bevel(x, y, w, h, white, ink);
        bevel(x + 1, y + 1, w - 2, h - 2, 0xD6DC, 0x738F);
    }

    void panel(int y, int h, const char *title, int scale) {
        rect(0, y, width, h, face);
        bevel(0, y, width, h, edge, 0);
        bevel(2, y + 1, 236, h - 3, ink, edge);
        rect(3, y + 2, 234, 8, shadow);
        rect(5, y + 4, 216, 4, brass);
        rect(5, y + 4, 216, 1, gold);
        rect(5, y + 7, 216, 1, 0x5A88);
        int size = (4 * int(strlen(title)) - 1) * scale;
        rect(120 - size / 2 - 4, y + 2, size + 8, 8, face);
        text(120 - size / 2, y + 3, title, white, scale);
        button(223, y + 3, 6, 6);
        rect(224, y + 6, 3, 1, dark);
        button(231, y + 3, 6, 6);
        text(232, y + 3, "X", dark);
        bevel(4, y + 10, 232, h - 13, ink, edge);
    }

    void triangle(int x, int y, bool leftward) {
        // Six columns, with two identical middle rows for an even height.
        static const uint8_t widths[] = {1, 3, 4, 6};
        for (int i = 0; i < 4; ++i) {
            int w = widths[i];
            int start = leftward ? x + 6 - w : x;
            rect(start, y + i, w, 1, dark);
            rect(start, y + 7 - i, w, 1, dark);
        }
    }

    void transport() {
        // Measure from the centre lines between pixels on the even-sized keys.
        constexpr int x = 13, y = 66, w = 20, h = 14;
        constexpr int cx = x + w / 2, cy = y + h / 2, iconY = cy - 4;
        for (int i = 0; i < 5; ++i) button(x + w * i, y, w, h);
        rect(cx - 5, iconY, 2, 8, dark);
        triangle(cx - 1, iconY, true);
        triangle(cx + w - 3, iconY, false);
        rect(cx + 2 * w - 5, iconY, 3, 8, dark);
        rect(cx + 2 * w + 2, iconY, 3, 8, dark);
        rect(cx + 3 * w - 4, iconY, 8, 8, dark);
        triangle(cx + 4 * w - 5, iconY, false);
        rect(cx + 4 * w + 3, iconY, 2, 8, dark);

        constexpr int eject = 128;
        button(eject - w / 2, cy - 6, w, 12);
        for (int i = 1; i <= 5; ++i) rect(eject - i, iconY + i - 1, 2 * i, 1, dark);
        rect(eject - 5, iconY + 6, 10, 2, dark);
    }

    void player(int channels) {
        panel(0, 89, "WINAMP", 2);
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
        for (int i = 0; i < 5; ++i) {
            rect(224 - i, 67 + i, 6, 1, gold);
            rect(225 - i, 73 + i, 5, 1, amber);
        }
        rect(219, 72, 11, 1, gold);
    }

    void equalizer() {
        panel(89, 85, "WINAMP EQUALIZER", 2);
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
};
} // namespace winamp
