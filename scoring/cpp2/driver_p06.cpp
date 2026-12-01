// Line-bridge driver for cpp2 p06-strings-bytes (tools/line_bridge.py). The
// referee writes this file as driver.cpp and compiles it with
//   c++ -std=c++20 -O1 -Wall -Werror -include slot_p06-strings-bytes.hpp
// so the candidate header supplies p06_decode and p06_encode. The driver only
// parses tokens and formats results; every refusal comes from the runtime's
// return code (1..8, one spec token each).
//   decode string|bytes MAX HEX -> ok BITS PAYLOADHEX | refuse REASON
//   encode string|bytes MAX HEX -> ok BITS WIREHEX    | refuse REASON
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

extern "C" int p06_decode(int is_string, uint64_t max, const unsigned char *in, size_t n, unsigned char *payload, size_t cap, size_t *len, int *bits);
extern "C" int p06_encode(int is_string, uint64_t max, const unsigned char *payload, size_t len, unsigned char *out, size_t cap, size_t *nout, int *bits);

namespace {

[[noreturn]] void die() { std::exit(1); }

void refuse(int rc) {
    static const char *const tokens[] = {nullptr, "past_end", "nonzero_padding", "trailing_data",
        "value_out_of_range", "invalid_value", "non_finite_float", "embedded_nul", "invalid_utf8"};
    if (rc < 1 || rc > 8) die();
    std::printf("refuse %s\n", tokens[rc]);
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

void say(const unsigned char *b, size_t n, int bits) {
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
    if (argc != 5) die();
    std::string op = argv[1], layout = argv[2], maxs = argv[3];
    int is_string;
    if (layout == "string") is_string = 1;
    else if (layout == "bytes") is_string = 0;
    else die();
    if (maxs.empty() || maxs.size() > 20 || (maxs[0] == '0' && maxs.size() > 1)) die();
    uint64_t max = 0;
    for (char ch : maxs) {
        if (ch < '0' || ch > '9') die();
        unsigned d = (unsigned)(ch - '0');
        if (max > (UINT64_MAX - d) / 10u) die();
        max = max * 10u + d;
    }
    std::vector<unsigned char> in = unhex(argv[4]);
    size_t len = 0;
    int bits = 0, rc;
    if (op == "decode") {
        std::vector<unsigned char> payload(in.size() + 1, 0);
        rc = p06_decode(is_string, max, in.data(), in.size(), payload.data(), payload.size(), &len, &bits);
        if (rc != 0) { refuse(rc); return 0; }
        if (len > payload.size()) die();
        say(payload.data(), len, bits);
        return 0;
    }
    if (op == "encode") {
        std::vector<unsigned char> out(in.size() + 16, 0);
        rc = p06_encode(is_string, max, in.data(), in.size(), out.data(), out.size(), &len, &bits);
        if (rc != 0) { refuse(rc); return 0; }
        if (len > out.size()) die();
        say(out.data(), len, bits);
        return 0;
    }
    die();
}
