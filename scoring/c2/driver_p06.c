/* Line-bridge driver for p06-strings-bytes (tools/line_bridge.py). Tokens
   arrive as argv: decode|encode string|bytes MAX HEX. It prints one line,
   "ok BITS HEX" or "refuse <spec token>": the candidate's return code 1..8
   maps to past_end, nonzero_padding, trailing_data, value_out_of_range,
   invalid_value, non_finite_float, embedded_nul, invalid_utf8. A malformed
   token or any other result exits 1 with no line. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "slot_p06-strings-bytes.h"

int p06_decode(int is_string, uint32_t max, const unsigned char *in, size_t n, unsigned char *payload, size_t cap, size_t *len, int *bits);
int p06_encode(int is_string, uint32_t max, const unsigned char *payload, size_t len, unsigned char *out, size_t cap, size_t *nout, int *bits);

#define MAXN 65535u
#define MAXB (MAXN + 64u)

static void die(void) { exit(1); }

static int hexval(int c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

static size_t unhex(const char *s, unsigned char *out, size_t cap) {
    size_t len = strlen(s), i;
    if (!strcmp(s, "-")) return 0;
    if (len == 0 || len % 2 || len / 2 > cap) die();
    for (i = 0; i < len; i += 2) {
        int a = hexval((unsigned char)s[i]), b = hexval((unsigned char)s[i + 1]);
        if (a < 0 || b < 0) die();
        out[i / 2] = (unsigned char)(a << 4 | b);
    }
    return len / 2;
}

static const char *const spec_token[9] = {
    0, "past_end", "nonzero_padding", "trailing_data", "value_out_of_range",
    "invalid_value", "non_finite_float", "embedded_nul", "invalid_utf8"
};

static void refuse(int rc) {
    if (rc < 1 || rc > 8) die();
    printf("refuse %s\n", spec_token[rc]);
    exit(0);
}

static void say(int bits, const unsigned char *b, size_t n) {
    size_t i;
    if (bits < 0) die();
    printf("ok %d ", bits);
    if (n == 0) fputs("-", stdout);
    for (i = 0; i < n; i++) printf("%02x", b[i]);
    putchar('\n');
}

int main(int argc, char **argv) {
    static unsigned char in[MAXB], out[MAXB];
    const char *m;
    uint32_t max = 0;
    size_t n, got = 0;
    int is_string, bits = 0, rc;
    if (argc != 5) die();
    if (!strcmp(argv[2], "string")) is_string = 1;
    else if (!strcmp(argv[2], "bytes")) is_string = 0;
    else die();
    m = argv[3];
    if (!*m || (m[0] == '0' && m[1]) || strlen(m) > 5) die();
    for (; *m; m++) {
        if (*m < '0' || *m > '9') die();
        max = max * 10u + (uint32_t)(*m - '0');
    }
    if (max < 1 || max > MAXN) die();
    n = unhex(argv[4], in, sizeof in);
    if (!strcmp(argv[1], "decode")) {
        rc = p06_decode(is_string, max, in, n, out, (size_t)max + 1, &got, &bits);
        if (rc) refuse(rc);
        if (got > max) die();
        say(bits, out, got);
        return 0;
    }
    if (!strcmp(argv[1], "encode")) {
        rc = p06_encode(is_string, max, in, n, out, sizeof out, &got, &bits);
        if (rc) refuse(rc);
        if (got != ((size_t)bits + 7) / 8 || got > sizeof out) die();
        say(bits, out, got);
        return 0;
    }
    die();
    return 1;
}
