// Line-bridge driver for cpp2 p04-floats-compressed (tools/line_bridge.py). The
// referee writes this file as driver.cpp and compiles it with
//   c++ -std=c++20 -O1 -Wall -Werror -include slot_p04-floats-compressed.hpp
// so the candidate header supplies the six p04_* functions below. The driver
// only parses tokens and formats results; every refusal comes from the
// runtime's return code, except a STEP that does not fit uint64_t
// ("refuse invalid_value"). Codes 1..8 map to one spec token each.
//   decode float32|float64 HEX                      -> ok IEEEBITSHEX | refuse REASON
//   encode float32|float64 IEEEBITSHEX              -> ok BITS HEX    | refuse REASON
//   decode compressed_float MIN MAX RESOLUTION HEX  -> ok BITS STEP   | refuse REASON
//   encode compressed_float MIN MAX RESOLUTION STEP -> ok BITS HEX    | refuse REASON
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

extern "C" int p04_decode_float32(const unsigned char *in, size_t n, uint32_t *ieee, int *bits);
extern "C" int p04_encode_float32(uint32_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);
extern "C" int p04_decode_float64(const unsigned char *in, size_t n, uint64_t *ieee, int *bits);
extern "C" int p04_encode_float64(uint64_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);
extern "C" int p04_decode_compressed(float min, float max, float res, const unsigned char *in, size_t n, uint64_t *integer, int *bits);
extern "C" int p04_encode_compressed(float min, float max, float res, uint64_t integer, unsigned char *out, size_t cap, size_t *nout, int *bits);

namespace {

[[noreturn]] void die() { std::exit(1); }

void refuse(int rc) {
    static const char *const tokens[] = {nullptr, "past_end", "nonzero_padding", "trailing_data",
        "value_out_of_range", "invalid_value", "non_finite_float", "embedded_nul", "invalid_utf8"};
    if (rc < 1 || rc > 8) die();
    std::printf("refuse %s\n", tokens[rc]);
}

// 0 ok, 1 not a decimal, 2 above 2^64-1
int parse_u64(const std::string &s, uint64_t *out) {
    if (s.empty() || s.size() > 1000) return 1;
    if (s[0] == '0' && s.size() > 1) return 1;
    uint64_t acc = 0;
    bool over = false;
    for (char ch : s) {
        if (ch < '0' || ch > '9') return 1;
        unsigned d = (unsigned)(ch - '0');
        if (acc > (UINT64_MAX - d) / 10u) over = true;
        else acc = acc * 10u + d;
    }
    if (over) return 2;
    *out = acc;
    return 0;
}

float parse_float(const char *s) {
    if (!*s) die();
    char *end = nullptr;
    float f = std::strtof(s, &end);
    if (end == s || *end != '\0') die();
    return f;
}

int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

std::vector<unsigned char> unhex(const std::string &s) {
    std::vector<unsigned char> out;
    if (s == "-") return out;
    if (s.empty() || s.size() % 2) die();
    for (size_t i = 0; i < s.size(); i += 2) {
        int a = nibble(s[i]), b = nibble(s[i + 1]);
        if (a < 0 || b < 0) die();
        out.push_back((unsigned char)((a << 4) | b));
    }
    return out;
}

uint64_t ieee_hex(const std::string &s, size_t digits) {
    if (s.size() != digits) die();
    uint64_t v = 0;
    for (char c : s) {
        int d = nibble(c);
        if (d < 0) die();
        v = (v << 4) | (uint64_t)d;
    }
    return v;
}

void say_bytes(const unsigned char *b, size_t n, int bits) {
    std::printf("ok %d ", bits);
    if (n == 0) std::fputs("-", stdout);
    for (size_t i = 0; i < n; i++) std::printf("%02x", b[i]);
    std::fputs("\n", stdout);
}

} // namespace

int main(int argc, char **argv) {
    // The same tokens also arrive as one line on stdin; drain it.
    char sink[4096];
    while (std::fread(sink, 1, sizeof sink, stdin) > 0) {}
    if (argc < 4) die();
    std::string op = argv[1], layout = argv[2];
    bool decode = op == "decode";
    if (!decode && op != "encode") die();
    unsigned char out[64];
    size_t nout = 0;
    int bits = 0, rc = 0;
    if (layout == "float32" || layout == "float64") {
        if (argc != 4) die();
        bool wide = layout == "float64";
        if (decode) {
            std::vector<unsigned char> in = unhex(argv[3]);
            if (wide) {
                uint64_t v = 0;
                rc = p04_decode_float64(in.data(), in.size(), &v, &bits);
                if (rc == 0) std::printf("ok %016llx\n", (unsigned long long)v);
            } else {
                uint32_t v = 0;
                rc = p04_decode_float32(in.data(), in.size(), &v, &bits);
                if (rc == 0) std::printf("ok %08lx\n", (unsigned long)v);
            }
        } else if (wide) {
            rc = p04_encode_float64(ieee_hex(argv[3], 16), out, sizeof out, &nout, &bits);
        } else {
            rc = p04_encode_float32((uint32_t)ieee_hex(argv[3], 8), out, sizeof out, &nout, &bits);
        }
        if (rc != 0) refuse(rc);
        else if (!decode) { if (nout > sizeof out) die(); say_bytes(out, nout, bits); }
        return 0;
    }
    if (layout == "compressed_float") {
        if (argc != 7) die();
        float min = parse_float(argv[3]), max = parse_float(argv[4]), res = parse_float(argv[5]);
        if (decode) {
            std::vector<unsigned char> in = unhex(argv[6]);
            uint64_t integer = 0;
            rc = p04_decode_compressed(min, max, res, in.data(), in.size(), &integer, &bits);
            if (rc != 0) refuse(rc);
            else std::printf("ok %d %llu\n", bits, (unsigned long long)integer);
            return 0;
        }
        uint64_t integer = 0;
        int prc = parse_u64(argv[6], &integer);
        if (prc == 1) die();
        if (prc == 2) { std::puts("refuse invalid_value"); return 0; }
        rc = p04_encode_compressed(min, max, res, integer, out, sizeof out, &nout, &bits);
        if (rc != 0) refuse(rc);
        else { if (nout > sizeof out) die(); say_bytes(out, nout, bits); }
        return 0;
    }
    die();
}
