/* Protocol driver for p03-ranged-int. Decode failures become "wire".
   Encode failures become "range". A transport problem exits 1 with no record. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if !defined(P03_HEADER_INCLUDED)
#include "slot_p03-ranged-int.h"
#endif
#ifdef __cplusplus
extern "C" {
#endif
int p03_decode(int64_t lo, int64_t hi, const unsigned char *in, size_t n, int64_t *value, int *bits);
int p03_encode(int64_t lo, int64_t hi, int64_t value, unsigned char *out, size_t cap, size_t *nout, int *bits);
#ifdef __cplusplus
}
#endif
typedef struct { const char *s, *e; } Cur;
typedef struct {
    char op[16], minv[48], maxv[48], bytes[160], integer[48];
    int saw_v, saw_slot, saw_op, saw_params, saw_input, saw_bytes, saw_integer, bytes_overlong;
} Req;
static void die(void) { exit(1); }
static int hex_nibble(unsigned char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}
static void skip(Cur *c) { while (c->s < c->e && (*c->s==' '||*c->s=='\t'||*c->s=='\n'||*c->s=='\r')) c->s++; }
static int peek(Cur *c) { skip(c); return c->s < c->e ? (unsigned char)*c->s : -1; }
static void expect_ch(Cur *c, char ch) { if (peek(c) != (unsigned char)ch) die(); c->s++; }
static int take_ch(Cur *c, char ch) { if (peek(c) == (unsigned char)ch) { c->s++; return 1; } return 0; }
static void parse_string(Cur *c, char *buf, size_t cap, int *overflow) {
    size_t n = 0; expect_ch(c, '"'); *overflow = 0;
    while (c->s < c->e) {
        unsigned char ch = (unsigned char)*c->s++;
        if (ch == '"') { if (!cap) die(); buf[*overflow ? 0 : n] = 0; return; }
        if (ch == '\\') {
            if (c->s >= c->e) die();
            unsigned char e = (unsigned char)*c->s++;
            if (e=='"'||e=='\\'||e=='/') ch = e;
            else if (e=='b') ch='\b'; else if (e=='f') ch='\f'; else if (e=='n') ch='\n';
            else if (e=='r') ch='\r'; else if (e=='t') ch='\t';
            else if (e=='u') {
                unsigned code = 0; int i;
                for (i = 0; i < 4; i++) { int h; if (c->s >= c->e) die(); h = hex_nibble((unsigned char)*c->s++); if (h < 0) die(); code = (code<<4)|(unsigned)h; }
                if (code >= 0x80) die();
                ch = (unsigned char)code;
            } else die();
        } else if (ch < 0x20) die();
        if (!*overflow && n + 1 < cap) buf[n++] = (char)ch; else *overflow = 1;
    }
    die();
}
static void parse_v(Cur *c) {
    skip(c); if (c->s >= c->e || *c->s != '1') die(); c->s++;
    if (c->s < c->e) { unsigned char n = (unsigned char)*c->s; if ((n>='0'&&n<='9')||n=='.'||n=='e'||n=='E'||n=='+'||n=='-') die(); }
}
static void parse_params(Cur *c, Req *r) {
    int saw_min=0, saw_max=0, ov=0; expect_ch(c,'{'); if (take_ch(c,'}')) die();
    for (;;) {
        char key[16]; parse_string(c, key, sizeof key, &ov); if (ov) die(); expect_ch(c, ':');
        if (!strcmp(key,"min")) { if (saw_min) die(); saw_min=1; parse_string(c, r->minv, sizeof r->minv, &ov); if (ov) die(); }
        else if (!strcmp(key,"max")) { if (saw_max) die(); saw_max=1; parse_string(c, r->maxv, sizeof r->maxv, &ov); if (ov) die(); }
        else die();
        if (take_ch(c,'}')) break;
        expect_ch(c, ',');
    }
    if (!saw_min || !saw_max) die();
}
static void parse_input(Cur *c, Req *r) {
    int ov=0; expect_ch(c,'{'); if (take_ch(c,'}')) return;
    for (;;) {
        char key[16]; parse_string(c, key, sizeof key, &ov); if (ov) die(); expect_ch(c, ':');
        if (!strcmp(key,"bytes")) { if (r->saw_bytes) die(); r->saw_bytes=1; parse_string(c, r->bytes, sizeof r->bytes, &ov); if (ov) r->bytes_overlong=1; }
        else if (!strcmp(key,"integer")) { if (r->saw_integer) die(); r->saw_integer=1; parse_string(c, r->integer, sizeof r->integer, &ov); if (ov) die(); }
        else die();
        if (take_ch(c,'}')) break;
        expect_ch(c, ',');
    }
}
static void parse_req(Cur *c, Req *r) {
    int ov=0; expect_ch(c,'{'); if (take_ch(c,'}')) die();
    for (;;) {
        char key[16]; parse_string(c, key, sizeof key, &ov); if (ov) die(); expect_ch(c, ':');
        if (!strcmp(key,"v")) { if (r->saw_v) die(); r->saw_v=1; parse_v(c); }
        else if (!strcmp(key,"slot")) { char slot[32]; if (r->saw_slot) die(); r->saw_slot=1; parse_string(c, slot, sizeof slot, &ov); if (ov || strcmp(slot,"p03-ranged-int")) die(); }
        else if (!strcmp(key,"op")) { if (r->saw_op) die(); r->saw_op=1; parse_string(c, r->op, sizeof r->op, &ov); if (ov) die(); }
        else if (!strcmp(key,"params")) { if (r->saw_params) die(); r->saw_params=1; parse_params(c, r); }
        else if (!strcmp(key,"input")) { if (r->saw_input) die(); r->saw_input=1; parse_input(c, r); }
        else die();
        if (take_ch(c,'}')) break;
        expect_ch(c, ',');
    }
}
static int parse_i64(const char *s, int64_t *out) {
    int neg=0; uint64_t acc=0; if (*s=='-') { neg=1; s++; }
    if (*s<'0'||*s>'9') return -1;
    if (*s=='0' && s[1]) return -1;
    for (; *s; s++) { unsigned d; if (*s<'0'||*s>'9') return -1; d=(unsigned)(*s-'0'); if (acc > (UINT64_MAX-d)/10ull) return -1; acc = acc*10ull+d; }
    if (!neg) { if (acc > (uint64_t)INT64_MAX) return -1; *out=(int64_t)acc; return 0; }
    if (acc > (uint64_t)INT64_MAX+1ull) return -1;
    *out = acc==(uint64_t)INT64_MAX+1ull ? INT64_MIN : -(int64_t)acc; return 0;
}
static void fmt_i64(char *dst, int64_t v) {
    char tmp[24]; int n=0; uint64_t u;
    if (v==INT64_MIN) { memcpy(dst, "-9223372036854775808", 21); return; }
    u = v<0 ? (uint64_t)(-v) : (uint64_t)v;
    do { tmp[n++]=(char)('0'+u%10ull); u/=10ull; } while (u);
    if (v<0) *dst++='-';
    while (n) *dst++=tmp[--n];
    *dst=0;
}
static void say_wire(void) { fputs("{\"ok\":false,\"reason\":\"wire\"}\n", stdout); }
static void say_range(void) { fputs("{\"ok\":false,\"reason\":\"range\"}\n", stdout); }
static void say_int(int64_t v, int bits) { char num[32]; fmt_i64(num, v); printf("{\"ok\":true,\"value\":{\"integer\":\"%s\",\"bits\":%d}}\n", num, bits); }
static void say_bytes(const unsigned char *b, size_t n, int bits) {
    size_t i; fputs("{\"ok\":true,\"value\":{\"bytes\":\"", stdout);
    for (i=0;i<n;i++) printf("%02x", b[i]);
    printf("\",\"bits\":%d}}\n", bits);
}
int main(void) {
    char buf[65536]; size_t n,i; Cur c; Req req; int64_t lo, hi;
    setvbuf(stdout, 0, _IONBF, 0);
    n = fread(buf, 1, sizeof buf, stdin);
    if (n==0 || n==sizeof buf || buf[n-1] != '\n') die();
    for (i=0;i+1<n;i++) if (buf[i]=='\n') die();
    memset(&req, 0, sizeof req); c.s=buf; c.e=buf+n-1; parse_req(&c, &req); skip(&c);
    if (c.s != c.e || !req.saw_v || !req.saw_slot || !req.saw_op || !req.saw_params || !req.saw_input) die();
    if (parse_i64(req.minv, &lo) || parse_i64(req.maxv, &hi)) die();
    if (!strcmp(req.op, "decode")) {
        unsigned char raw[64]; size_t hexlen, nbytes, k; int64_t value=0; int bits=0, rc;
        if (!req.saw_bytes) die();
        if (req.bytes_overlong) { say_wire(); return 0; }
        hexlen = strlen(req.bytes);
        if (hexlen % 2u) { say_wire(); return 0; }
        nbytes = hexlen/2u; if (nbytes > sizeof raw) { say_wire(); return 0; }
        for (k=0;k<hexlen;k+=2) {
            int a=hex_nibble((unsigned char)req.bytes[k]), b=hex_nibble((unsigned char)req.bytes[k+1]);
            if (a<0||b<0) { say_wire(); return 0; }
            raw[k/2]=(unsigned char)((a<<4)|b);
        }
        rc = p03_decode(lo, hi, raw, nbytes, &value, &bits);
        if (rc) { say_wire(); return 0; }
        say_int(value, bits); return 0;
    }
    if (!strcmp(req.op, "encode")) {
        unsigned char out[16]; size_t nout=0; int bits=0; int64_t value; int rc;
        if (!req.saw_integer) die();
        if (parse_i64(req.integer, &value)) { say_range(); return 0; }
        rc = p03_encode(lo, hi, value, out, sizeof out, &nout, &bits);
        if (rc) { say_range(); return 0; }
        say_bytes(out, nout, bits); return 0;
    }
    die();
}
