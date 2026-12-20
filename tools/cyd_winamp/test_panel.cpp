#include "winamp_panel.h"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace winamp;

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
    std::vector<uint16_t> frame(width * height);
    for (int channels = 0; channels <= 2; ++channels) {
        Panel(frame.data(), 0, 0, width, height).draw(channels);
        checkTransport(frame);
        auto check = [&](int x, int y, int w, int h) {
            std::vector<uint16_t> buf(w * h + 2, 0xdead);
            Panel(buf.data() + 1, x, y, w, h).draw(channels);
            assert(buf.front() == 0xdead && buf.back() == 0xdead);
            for (int row = 0; row < h; ++row)
                assert(!memcmp(buf.data() + 1 + row * w,
                               frame.data() + (row + y) * width + x, w * 2));
        };
        for (int y = 0; y < height; y += 4) check(0, y, width, 4);
        check(3, 1, 233, 9);
        check(11, 65, 129, 17);
        check(79, 89, 91, 11);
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
