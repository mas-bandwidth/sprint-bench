// Trial driver for cpp2 p07-packet-arrays: the token driver, plus a check of
// the packet-end refusal token.
//
// The card gives every refused packet exactly one of past_end, trailing_data
// and nonzero_padding, decided by the bounds, the count code and the packet's
// length. The line bridge folds the three into one ledger reason, so which of
// them was returned is checked here: another of the three is passed on as a
// token the bridge does not know, which fails the case.
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
#include SLOT_HEADER

namespace trial {

inline bool decimal(const char *text, std::uint64_t &out) {
    if (!text[0] || (text[0] == '0' && text[1])) return false;
    out = 0;
    for (const char *p = text; *p; ++p) {
        if (*p < '0' || *p > '9' || p - text >= 9) return false;
        out = out * 10 + static_cast<std::uint64_t>(*p - '0');
    }
    return true;
}

inline int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

// The packet-end token the card assigns to a decode request, or "" when the
// request is none of this check's business: not a decode, a count code above
// the span (the ledger names that refusal), or a well-formed packet.
inline std::string end_token(const std::vector<std::string> &tokens) {
    if (tokens.size() != 5 || tokens[0] != "decode") return "";
    const bool counted = tokens[1] == "counted";
    if (!counted && tokens[1] != "fixed") return "";
    std::uint64_t lo = 0, hi = 0;
    if (!decimal(tokens[2].c_str(), lo) || !decimal(tokens[3].c_str(), hi) || lo > hi) return "";
    std::vector<unsigned char> data;
    if (tokens[4] != "-") {
        const std::string &text = tokens[4];
        if (text.size() % 2 != 0) return "";
        for (std::size_t i = 0; i < text.size(); i += 2) {
            const int a = nibble(text[i]), b = nibble(text[i + 1]);
            if (a < 0 || b < 0) return "";
            data.push_back(static_cast<unsigned char>(a << 4 | b));
        }
    }
    const std::uint64_t total = static_cast<std::uint64_t>(data.size()) * 8;
    std::uint64_t count = lo, used = 0;
    if (counted) {
        std::uint64_t width = 0;
        for (std::uint64_t span = hi - lo; span; span >>= 1) ++width;
        if (width > total) return "past_end";
        std::uint64_t window = 0;
        for (std::size_t i = 0; i < data.size() && i < 8; ++i) window |= static_cast<std::uint64_t>(data[i]) << (8 * i);
        const std::uint64_t code = window & ((std::uint64_t{1} << width) - 1);
        if (code > hi - lo) return "";
        count = lo + code;
        used = width;
    }
    used += 16 * count;
    if (total < used) return "past_end";
    if (total - used >= 8) return "trailing_data";
    if (used % 8 != 0 && (data[static_cast<std::size_t>(used / 8)] >> (used % 8)) != 0) return "nonzero_padding";
    return "";
}

}  // namespace trial

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    const std::vector<std::string> copy(argv + 1, argv + argc);
    const std::string end = trial::end_token(copy);  // from the driver's own copy, before the call
    std::vector<const char *> tokens;
    for (int i = 1; i < argc; ++i) tokens.push_back(argv[i]);

    std::size_t length = 0;
    const char *borrowed = SLOT_RUN(argc - 1, tokens.data(), &length);
    if (!borrowed || !length) return 1;
    std::string reply(borrowed, length);
    for (const char c : reply) {
        const unsigned char ch = static_cast<unsigned char>(c);
        if (ch < 32 || ch > 126) return 1;
    }
    if (!end.empty() && reply != "refuse " + end &&
        (reply == "refuse past_end" || reply == "refuse trailing_data" || reply == "refuse nonzero_padding"))
        reply = "refuse wrong_refusal_token";
    const bool ok = std::fwrite(reply.data(), 1, reply.size(), stdout) == reply.size() && std::putchar('\n') != EOF;
    return ok ? 0 : 1;
}
