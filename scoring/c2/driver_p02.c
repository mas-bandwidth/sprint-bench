/* Line-bridge driver for p02-int-bits (tools/line_bridge.py). Tokens arrive as
   argv: decode WIDTHS HEX | encode WIDTHS V1,...,Vn. It prints one line:
   "ok ..." or "refuse <spec token>": the candidate's return code 1..8 maps to
   past_end, nonzero_padding, trailing_data, value_out_of_range, invalid_value,
   non_finite_float, embedded_nul, invalid_utf8. A value that does not fit 64
   unsigned bits is the driver's own invalid_value. A malformed token or any
   other result exits 1 with no line. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "slot_p02-int-bits.h"

int p02_decode(const int *widths, size_t count, const unsigned char *in, size_t n, uint64_t *values, int *bits);
int p02_encode(const int *widths, size_t count, const uint64_t *values, unsigned char *out, size_t cap, size_t *nout, int *bits);

#define MAXF 256
#define MAXB 8192

static void die(void) { exit(1); }

static const char *const spec_token[9] = {
    0, "past_end", "nonzero_padding", "trailing_data", "value_out_of_range",
    "invalid_value", "non_finite_float", "embedded_nul", "invalid_utf8"
};

static void refuse(int rc) {
    if (rc < 1 || rc > 8) die();
    printf("refuse %s\n", spec_token[rc]);
    exit(0);
}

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

/* 0 ok, 1 too large for 64 bits; malformed text exits. */
static int parse_u64(const char *s, size_t len, uint64_t *out) {
    uint64_t acc = 0; size_t i; int big = 0;
    if (len == 0 || (s[0] == '0' && len > 1)) die();
    for (i = 0; i < len; i++) {
        unsigned d;
        if (s[i] < '0' || s[i] > '9') die();
        d = (unsigned)(s[i] - '0');
        if (big || acc > (UINT64_MAX - d) / 10u) big = 1; else acc = acc * 10u + d;
    }
    *out = acc;
    return big;
}

/* splits a comma list into values; returns the count. *big set when any
   value exceeds 64 bits. */
static size_t parse_list(const char *s, uint64_t *vals, int *big) {
    size_t n = 0;
    *big = 0;
    for (;;) {
        const char *c = strchr(s, ',');
        size_t len = c ? (size_t)(c - s) : strlen(s);
        if (n == MAXF) die();
        if (parse_u64(s, len, &vals[n])) *big = 1;
        n++;
        if (!c) return n;
        s = c + 1;
    }
}

int main(int argc, char **argv) {
    static uint64_t wv[MAXF], vals[MAXF];
    static int widths[MAXF];
    static unsigned char buf[MAXB];
    size_t nf, i;
    int big = 0, bits = 0, rc;
    if (argc != 4) die();
    nf = parse_list(argv[2], wv, &big);
    if (big) die();
    for (i = 0; i < nf; i++) {
        if (wv[i] > 4096) die();
        widths[i] = (int)wv[i];
    }
    if (!strcmp(argv[1], "decode")) {
        size_t n = unhex(argv[3], buf, sizeof buf);
        rc = p02_decode(widths, nf, buf, n, vals, &bits);
        if (rc) refuse(rc);
        fputs("ok", stdout);
        for (i = 0; i < nf; i++) printf(" %llu", (unsigned long long)vals[i]);
        putchar('\n');
        return 0;
    }
    if (!strcmp(argv[1], "encode")) {
        size_t nv = parse_list(argv[3], vals, &big), nout = 0;
        if (nv != nf) die();
        if (big) refuse(5);
        rc = p02_encode(widths, nf, vals, buf, sizeof buf, &nout, &bits);
        if (rc) refuse(rc);
        if (bits < 0 || nout != ((size_t)bits + 7) / 8 || nout > sizeof buf) die();
        printf("ok %d ", bits);
        if (nout == 0) fputs("-", stdout);
        for (i = 0; i < nout; i++) printf("%02x", buf[i]);
        putchar('\n');
        return 0;
    }
    die();
    return 1;
}
