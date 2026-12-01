// Line-bridge driver for cpp2 p02-int-bits (tools/line_bridge.py). The referee
// writes this file as driver.cpp and compiles it with
//   c++ -std=c++20 -O1 -Wall -Werror -include slot_p02-int-bits.hpp
// so the candidate header supplies p02_decode and p02_encode. The driver only
// parses tokens and formats results; every refusal comes from the runtime's
// return code (1..8, one spec token each), except an encode value that does
// not fit uint64_t ("refuse invalid_value").
//   decode WIDTHS HEX          -> ok V1 ... Vn | refuse TOKEN
//   encode WIDTHS V1,...,Vn    -> ok BITS HEX  | refuse TOKEN
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

extern "C" int p02_decode(const int *widths, size_t nfields, const unsigned char *in, size_t n, uint64_t *values, int *bits);
extern "C" int p02_encode(const int *widths, size_t nfields, const uint64_t *values, unsigned char *out, size_t cap, size_t *nout, int *bits);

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

std::vector<std::string> split(const std::string &s) {
    std::vector<std::string> parts;
    size_t start = 0;
    for (;;) {
        size_t comma = s.find(',', start);
        parts.push_back(s.substr(start, comma == std::string::npos ? std::string::npos : comma - start));
        if (comma == std::string::npos) return parts;
        start = comma + 1;
    }
}

int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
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

void put_hex(const unsigned char *b, size_t n) {
    if (n == 0) { std::fputs("-", stdout); return; }
    for (size_t i = 0; i < n; i++) std::printf("%02x", b[i]);
}

} // namespace

int main(int argc, char **argv) {
    // The same tokens also arrive as one line on stdin; drain it.
    char sink[4096];
    while (std::fread(sink, 1, sizeof sink, stdin) > 0) {}
    if (argc != 4) die();
    std::string op = argv[1];
    std::vector<int> widths;
    for (const std::string &w : split(argv[2])) {
        uint64_t v = 0;
        if (parse_u64(w, &v) != 0 || v > 1000) die();
        widths.push_back((int)v);
    }
    size_t total = 0;
    for (int w : widths) total += (size_t)w;
    if (op == "decode") {
        std::vector<unsigned char> in = unhex(argv[3]);
        std::vector<uint64_t> values(widths.size(), 0);
        int bits = 0;
        int rc = p02_decode(widths.data(), widths.size(), in.data(), in.size(), values.data(), &bits);
        if (rc != 0) { refuse(rc); return 0; }
        std::fputs("ok", stdout);
        for (uint64_t v : values) std::printf(" %llu", (unsigned long long)v);
        std::fputs("\n", stdout);
        return 0;
    }
    if (op == "encode") {
        std::vector<std::string> toks = split(argv[3]);
        if (toks.size() != widths.size()) die();
        std::vector<uint64_t> values;
        for (const std::string &t : toks) {
            uint64_t v = 0;
            int rc = parse_u64(t, &v);
            if (rc == 1) die();
            if (rc == 2) { std::puts("refuse invalid_value"); return 0; }
            values.push_back(v);
        }
        std::vector<unsigned char> out(total / 8 + 16, 0);
        size_t nout = 0;
        int bits = 0;
        int rc = p02_encode(widths.data(), widths.size(), values.data(), out.data(), out.size(), &nout, &bits);
        if (rc != 0) { refuse(rc); return 0; }
        if (nout > out.size()) die();
        std::printf("ok %d ", bits);
        put_hex(out.data(), nout);
        std::fputs("\n", stdout);
        return 0;
    }
    die();
}
