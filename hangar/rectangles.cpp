// Build simple TrueType outlines for the indexed image planes at build time.
// Each label gets a set of maximal horizontal runs, joined vertically when
// the run above has the same start, width and label.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <map>
#include <vector>

using Bytes = std::vector<uint8_t>;
using Label = uint32_t;
struct Rect { int left, top, right, bottom; };
using Shapes = std::vector<Rect>;

static void word(Bytes &out, int value) {
    out.push_back(value >> 8);
    out.push_back(value);
}

// A zero delta consumes no bytes. Short deltas store their sign in the flag.
static int delta(int d, Bytes &stream, int short_bit, int positive_bit) {
    if (!d) return positive_bit;
    if (std::abs(d) < 256) {
        stream.push_back(std::abs(d));
        return short_bit | (d > 0 ? positive_bit : 0);
    }
    word(stream, d);
    return 0;
}

static void emit(Bytes &out, Label key, const Shapes &rects) {
    // Limit points per glyph to 48,000. Split very busy planes if necessary.
    for (size_t start = 0; start < rects.size(); start += 12000) {
        int count = std::min<size_t>(12000, rects.size() - start);
        Bytes flags, xs, ys;
        int px = 0, py = 0, last = -1, repeat = 0;
        int xmin = 2560, xmax = 0, ymin = 1600, ymax = 0;
        auto point = [&](int x, int y) {
            int flag = 1 | delta(x - px, xs, 2, 16) | delta(y - py, ys, 4, 32);
            px = x;
            py = y;
            if (flag == last && repeat < 255) {
                if (++repeat == 1) flags.push_back(flag);
                else {
                    flags[flags.size() - 2] = flag | 8;
                    flags.back() = repeat;
                }
            } else {
                flags.push_back(flag);
                last = flag;
                repeat = 0;
            }
        };
        for (int i = 0; i < count; ++i) {
            const Rect &r = rects[start + i];
            int x = 8 * r.left, y = 1600 - 8 * r.bottom;
            int right = 8 * r.right, top = 1600 - 8 * r.top;
            xmin = std::min(xmin, x);
            xmax = std::max(xmax, right);
            ymin = std::min(ymin, y);
            ymax = std::max(ymax, top);
            point(x, y);
            point(x, top);
            point(right, top);
            point(right, y);
        }
        // Prefix each glyf record with a label and its byte length.
        int size = 12 + count * 2 + flags.size() + xs.size() + ys.size();
        word(out, key >> 16);
        word(out, key);
        word(out, size >> 16);
        word(out, size);
        word(out, count);
        word(out, xmin);
        word(out, ymin);
        word(out, xmax);
        word(out, ymax);
        for (int i = 0; i < count; ++i) word(out, i * 4 + 3);
        word(out, 0); // No per-glyph instructions.
        for (auto part : {&flags, &xs, &ys})
            out.insert(out.end(), part->begin(), part->end());
    }
}

extern "C" int encode(const Label *pixels, int height, int width, int offset,
                      int opaque, uint8_t *dest, int capacity) {
    if (width <= 0 || width > 320 || height <= 0 || offset < 0 ||
        height > 200 || offset > 200 - height) return -1;
    std::map<Label, Shapes> planes;
    int ends[320] = {}, indices[320] = {};
    Label previous[320] = {}, background = 0;
    size_t largest = 0;
    for (int y = offset; y < offset + height; ++y, pixels += width) {
        for (int x = 0, right; x < width; x = right) {
            Label c = pixels[x];
            right = x + 1;
            while (right < width && pixels[right] == c) ++right;
            if (c == UINT32_MAX) {
                std::fill(ends + x, ends + right, 0);
                continue;
            }
            auto &rects = planes[c];
            if (ends[x] == right && c == previous[x]) {
                ++rects[indices[x]].bottom;
            } else {
                indices[x] = rects.size();
                rects.push_back({x, y, right, y + 1});
                if (rects.size() > largest) {
                    largest = rects.size();
                    background = c;
                }
            }
            ends[x] = right;
            previous[x] = c;
            std::fill(ends + x + 1, ends + right, 0);
        }
    }
    Bytes out;
    if (opaque && largest) emit(out, background, {{0, offset, width, offset + height}});
    for (const auto &[label, rects] : planes)
        if (!opaque || label != background) emit(out, label, rects);
    if (out.size() > static_cast<size_t>(capacity)) return -1;
    if (!out.empty()) std::memcpy(dest, out.data(), out.size());
    return out.size();
}
