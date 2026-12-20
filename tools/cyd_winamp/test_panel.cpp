#include "winamp_panel.h"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace winamp;

int main() {
    std::vector<uint16_t> frame(width * height);
    for (int channels = 0; channels <= 2; ++channels) {
        Panel(frame.data(), 0, 0, width, height).draw(channels);
        auto check = [&](int x, int y, int w, int h) {
            std::vector<uint16_t> buf(w * h + 2, 0xdead);
            Panel(buf.data() + 1, x, y, w, h).draw(channels);
            assert(buf.front() == 0xdead && buf.back() == 0xdead);
            for (int row = 0; row < h; ++row)
                assert(!memcmp(buf.data() + 1 + row * w,
                               frame.data() + (row + y) * width + x, w * 2));
        };
        for (int y = 0; y < height; y += 4) check(0, y, width, 4);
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
