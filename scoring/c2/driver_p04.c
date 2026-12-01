/* Line-bridge driver for p04-floats-compressed (tools/line_bridge.py). Tokens
   arrive as argv:
     decode float32|float64 HEX            encode float32|float64 IEEEBITSHEX
     decode compressed_float MIN MAX RES HEX
     encode compressed_float MIN MAX RES STEP
   It prints one line, "ok ..." or "refuse <spec token>": the candidate's
   return code 1..8 maps to past_end, nonzero_padding, trailing_data,
   value_out_of_range, invalid_value, non_finite_float, embedded_nul,
   invalid_utf8. A STEP above 2^32-1 is the driver's own invalid_value. A
   malformed token or any other result exits 1 with no line. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "slot_p04-floats-compressed.h"

int p04_f32_decode(const unsigned char *in, size_t n, uint32_t *ieee, int *bits);
int p04_f32_encode(uint32_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);
int p04_f64_decode(const unsigned char *in, size_t n, uint64_t *ieee, int *bits);
int p04_f64_encode(uint64_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);
int p04_compressed_decode(float min, float max, float resolution, const unsigned char *in, size_t n, uint32_t *integer, int *bits);
int p04_compressed_encode(float min, float max, float resolution, uint32_t integer, unsigned char *out, size_t cap, size_t *nout, int *bits);

#define MAXB 4096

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

static uint64_t ieee_bits(const char *s, size_t digits) {
    uint64_t v = 0; size_t i;
    if (strlen(s) != digits) die();
    for (i = 0; i < digits; i++) {
        int h = hexval((unsigned char)s[i]);
        if (h < 0) die();
        v = v << 4 | (uint64_t)h;
    }
    return v;
}

static float decimal(const char *s) {
    char *end = 0;
    float f;
    if (!*s) die();
    f = strtof(s, &end);
    if (!end || *end) die();
    return f;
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

static void say_wire(const unsigned char *b, size_t nout, int bits) {
    size_t i;
    if (bits < 0 || nout != ((size_t)bits + 7) / 8 || nout > MAXB) die();
    printf("ok %d ", bits);
    if (nout == 0) fputs("-", stdout);
    for (i = 0; i < nout; i++) printf("%02x", b[i]);
    putchar('\n');
}

int main(int argc, char **argv) {
    static unsigned char buf[MAXB];
    size_t n, nout = 0;
    int bits = 0, rc, dec;
    if (argc < 4) die();
    if (!strcmp(argv[1], "decode")) dec = 1;
    else if (!strcmp(argv[1], "encode")) dec = 0;
    else die();
    if (!strcmp(argv[2], "float32") || !strcmp(argv[2], "float64")) {
        int wide = argv[2][5] == '6';
        if (argc != 4) die();
        if (dec) {
            n = unhex(argv[3], buf, sizeof buf);
            if (wide) {
                uint64_t v = 0;
                rc = p04_f64_decode(buf, n, &v, &bits);
                if (rc) refuse(rc);
                printf("ok %016llx\n", (unsigned long long)v);
            } else {
                uint32_t v = 0;
                rc = p04_f32_decode(buf, n, &v, &bits);
                if (rc) refuse(rc);
                printf("ok %08lx\n", (unsigned long)v);
            }
            return 0;
        }
        if (wide) rc = p04_f64_encode(ieee_bits(argv[3], 16), buf, sizeof buf, &nout, &bits);
        else rc = p04_f32_encode((uint32_t)ieee_bits(argv[3], 8), buf, sizeof buf, &nout, &bits);
        if (rc) refuse(rc);
        say_wire(buf, nout, bits);
        return 0;
    }
    if (!strcmp(argv[2], "compressed_float")) {
        float lo, hi, res;
        if (argc != 7) die();
        lo = decimal(argv[3]); hi = decimal(argv[4]); res = decimal(argv[5]);
        if (dec) {
            uint32_t integer = 0;
            n = unhex(argv[6], buf, sizeof buf);
            rc = p04_compressed_decode(lo, hi, res, buf, n, &integer, &bits);
            if (rc) refuse(rc);
            printf("ok %d %lu\n", bits, (unsigned long)integer);
            return 0;
        } else {
            const char *s = argv[6];
            uint64_t step = 0; size_t i, len = strlen(s);
            if (len == 0 || (s[0] == '0' && len > 1)) die();
            for (i = 0; i < len; i++) {
                if (s[i] < '0' || s[i] > '9') die();
                if (len > 10) continue;
                step = step * 10u + (uint64_t)(s[i] - '0');
            }
            if (len > 10 || step > UINT32_MAX) refuse(5);
            rc = p04_compressed_encode(lo, hi, res, (uint32_t)step, buf, sizeof buf, &nout, &bits);
            if (rc) refuse(rc);
            say_wire(buf, nout, bits);
            return 0;
        }
    }
    die();
    return 1;
}
