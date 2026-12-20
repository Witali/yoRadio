#include "winamp_panel.h"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace winamp;

static void checkSliders() {
    int8_t eq[11] = {};
    uint16_t row[width];
    Panel strip(row, 0, 48, width, 1);
    strip.drawSliders(50, defaultBrightness, eq);
    for (int x = 156; x < 187; ++x)
        assert((row[x] == 0x2ea0) == (x < 167 || x > 175));

    assert(levelColor(0) == 0x26e3);
    assert(levelColor(50) == 0xfee3);
    assert(levelColor(100) == 0xf8a3);
    for (int v = 0; v <= 100; ++v) {
        const int brightness = v < 5 ? 5 : v;
        strip.drawSliders(v, brightness, eq);
        int green = 0, colored = 0;
        for (int x = 156; x < 187; ++x) green += row[x] == 0x2ea0;
        for (int x = 96; x < 150; ++x) colored += row[x] == levelColor(v);
        // At the ends a handle overhangs the rail by up to two pixels.
        assert(green >= 22 && green <= 24);
        assert(colored >= 45 && colored <= 47);
    }

    std::vector<uint16_t> buf(48 * width);
    for (int db = -12; db <= 12; ++db) {
        for (auto &gain : eq) gain = db;
        Panel(buf.data(), 0, 116, width, 48).drawSliders(60, defaultBrightness, eq);
        for (int x : bands) {
            int y = 140 - db * 20 / 12;
            for (int j = 117; j < 163; ++j) {
                const bool lit = j < y - 4 || j >= y + 4;
                assert((buf[(j - 116) * width + x] == levelColor((db + 12) * 100 / 24)) == lit);
            }
        }
    }
}

static void checkTransport(const std::vector<uint16_t> &frame) {
    auto icon = [&](int x, int y) {
        const auto pixel = frame[y * width + x];
        return pixel == 0x5b6f || pixel == 0x9d36;
    };
    for (int i = 0; i < 6; ++i) {
        const int x = i == 5 ? 118 : 13 + i * 20;
        const int y = i == 5 ? 67 : 66;
        const int h = i == 5 ? 12 : 14;
        int l = 20, r = -1, t = h, b = -1;
        for (int dy = 0; dy < h; ++dy) {
            for (int dx = 0; dx < 20; ++dx) {
                if (!icon(x + dx, y + dy)) continue;
                if (dx < l) l = dx;
                if (dx > r) r = dx;
                if (dy < t) t = dy;
                if (dy > b) b = dy;
            }
        }
        assert(l <= r && l == 19 - r && t == h - 1 - b);
        assert(l >= 2 && t >= 2 && b - t + 1 == 8);
    }
    for (int y = 66; y < 80; ++y)
        for (int x = 0; x < 20; ++x)
            assert(icon(13 + x, y) == icon(112 - x, y));
}

int main() {
    checkSliders();
    std::vector<uint16_t> frame(width * height);
    const int8_t eq[] = {-12, -9, -5, -3, -1, 0, 2, 5, 8, 10, 12};
    for (int channels = 0; channels <= 2; ++channels) {
        auto render = [&](Panel panel) {
            panel.draw(channels);
            panel.drawSliders(60, defaultBrightness, eq);
        };
        render(Panel(frame.data(), 0, 0, width, height));
        // The main window buttons share a face with opposite highlight positions.
        for (int y = 0; y < 5; ++y)
            for (int x = 0; x < 6; ++x)
                assert(frame[(3 + y) * width + 214 + x] == frame[(7 - y) * width + 223 + x]);
        assert(frame[7 * width + 215] == 0xC639);
        checkTransport(frame);
        auto check = [&](int x, int y, int w, int h) {
            std::vector<uint16_t> buf(w * h + 2, 0xdead);
            render(Panel(buf.data() + 1, x, y, w, h));
            assert(buf.front() == 0xdead && buf.back() == 0xdead);
            for (int row = 0; row < h; ++row)
                assert(!memcmp(buf.data() + 1 + row * w,
                               frame.data() + (row + y) * width + x, w * 2));
        };
        for (int y = 0; y < height; y += 4) check(0, y, width, 4);
        check(3, 1, 233, 9);
        check(11, 65, 129, 17);
        check(79, 89, 91, 11);
        check(77, 103, 95, 11);
        for (int cx : bands) check(cx - 6, 114, 13, 52);
        check(94, 44, 58, 9);
        check(154, 44, 35, 9);
        check(189, 32, 43, 8);
        check(15, 55, 217, 9);
        check(233, 183, 6, 122);
        assert(frame[33 * width + 189] == (channels == 1 ? 0x07e0 : 0x4229));
        assert(frame[33 * width + 210] == (channels == 2 ? 0x07e0 : 0x4229));
    }
    puts("Full frame, four-row strips and partial repaints agree.");
}
