package schema;

import java.io.IOException;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;

public final class Driver {
    private static final class Req {
        String op = "";
        String min = "";
        String max = "";
        String bytes = "";
        String integer = "";
        boolean sawV, sawSlot, sawOp, sawParams, sawInput, sawBytes, sawInteger;
    }

    public static void main(String[] args) {
        byte[] raw;
        try {
            raw = System.in.readAllBytes();
        } catch (IOException ex) {
            die();
            return;
        }
        if (raw.length == 0 || raw[raw.length - 1] != '\n') die();
        for (int i = 0; i < raw.length - 1; i++) if (raw[i] == '\n') die();
        String text;
        try {
            CharsetDecoder dec = StandardCharsets.UTF_8.newDecoder();
            dec.onMalformedInput(CodingErrorAction.REPORT);
            dec.onUnmappableCharacter(CodingErrorAction.REPORT);
            text = dec.decode(java.nio.ByteBuffer.wrap(raw, 0, raw.length - 1)).toString();
        } catch (CharacterCodingException ex) {
            die();
            return;
        }
        Req req = new Req();
        Cur c = new Cur(text);
        parseReq(c, req);
        c.skip();
        if (c.i != c.s.length() || !req.sawV || !req.sawSlot || !req.sawOp || !req.sawParams || !req.sawInput) die();
        long lo, hi;
        try {
            lo = parseI64(req.min);
            hi = parseI64(req.max);
        } catch (IllegalArgumentException ex) {
            die();
            return;
        }
        if ("decode".equals(req.op)) {
            if (!req.sawBytes || req.sawInteger) die();
            byte[] data;
            try {
                data = hex(req.bytes);
            } catch (IllegalArgumentException ex) {
                sayWire();
                return;
            }
            long[] value = new long[1];
            int[] bits = new int[1];
            if (P03.decode(lo, hi, data, value, bits) != 0) {
                sayWire();
                return;
            }
            sayInt(value[0], bits[0]);
            return;
        }
        if ("encode".equals(req.op)) {
            if (!req.sawInteger || req.sawBytes) die();
            long value;
            try {
                value = parseI64(req.integer);
            } catch (IllegalArgumentException ex) {
                sayRange();
                return;
            }
            byte[] out = new byte[8];
            int[] nout = new int[1];
            int[] bits = new int[1];
            if (P03.encode(lo, hi, value, out, nout, bits) != 0) {
                sayRange();
                return;
            }
            sayBytes(out, nout[0], bits[0]);
            return;
        }
        die();
    }

    private static void die() { System.exit(1); }

    private static void sayWire() { System.out.print("{\"ok\":false,\"reason\":\"wire\"}\n"); }

    private static void sayRange() { System.out.print("{\"ok\":false,\"reason\":\"range\"}\n"); }

    private static void sayInt(long v, int bits) {
        System.out.print("{\"ok\":true,\"value\":{\"integer\":\"" + v + "\",\"bits\":" + bits + "}}\n");
    }

    private static void sayBytes(byte[] b, int n, int bits) {
        StringBuilder sb = new StringBuilder();
        sb.append("{\"ok\":true,\"value\":{\"bytes\":\"");
        for (int i = 0; i < n; i++) {
            int u = b[i] & 0xff;
            sb.append("0123456789abcdef".charAt(u >>> 4));
            sb.append("0123456789abcdef".charAt(u & 0xf));
        }
        sb.append("\",\"bits\":").append(bits).append("}}\n");
        System.out.print(sb);
    }

    private static long parseI64(String s) {
        if (s.isEmpty()) throw new IllegalArgumentException();
        int i = 0;
        boolean neg = false;
        if (s.charAt(0) == '-') {
            neg = true;
            i++;
            if (i == s.length()) throw new IllegalArgumentException();
        }
        if (s.charAt(i) == '0' && i + 1 != s.length()) throw new IllegalArgumentException();
        long acc = 0;
        for (; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch < '0' || ch > '9') throw new IllegalArgumentException();
            int d = ch - '0';
            if (neg) {
                if (acc < (Long.MIN_VALUE + d) / 10) throw new IllegalArgumentException();
                acc = acc * 10 - d;
            } else {
                if (acc > (Long.MAX_VALUE - d) / 10) throw new IllegalArgumentException();
                acc = acc * 10 + d;
            }
        }
        return acc;
    }

    private static byte[] hex(String s) {
        if ((s.length() & 1) != 0) throw new IllegalArgumentException();
        byte[] out = new byte[s.length() / 2];
        for (int i = 0; i < s.length(); i += 2) {
            int a = nibble(s.charAt(i));
            int b = nibble(s.charAt(i + 1));
            if (a < 0 || b < 0) throw new IllegalArgumentException();
            out[i / 2] = (byte) ((a << 4) | b);
        }
        return out;
    }

    private static int nibble(char c) {
        if (c >= '0' && c <= '9') return c - '0';
        if (c >= 'a' && c <= 'f') return c - 'a' + 10;
        if (c >= 'A' && c <= 'F') return c - 'A' + 10;
        return -1;
    }

    private static final class Cur {
        final String s;
        int i;
        Cur(String s) { this.s = s; }
        void skip() {
            while (i < s.length()) {
                char c = s.charAt(i);
                if (c != ' ' && c != '\t' && c != '\n' && c != '\r') break;
                i++;
            }
        }
        char peek() {
            skip();
            if (i >= s.length()) die();
            return s.charAt(i);
        }
        void expect(char c) {
            if (peek() != c) die();
            i++;
        }
        boolean take(char c) {
            if (i < s.length()) skip();
            if (i < s.length() && s.charAt(i) == c) { i++; return true; }
            return false;
        }
    }

    private static String parseString(Cur c) {
        c.expect('"');
        StringBuilder sb = new StringBuilder();
        while (c.i < c.s.length()) {
            char ch = c.s.charAt(c.i++);
            if (ch == '"') return sb.toString();
            if (ch == '\\') {
                if (c.i >= c.s.length()) die();
                char e = c.s.charAt(c.i++);
                if (e == '"' || e == '\\' || e == '/') ch = e;
                else if (e == 'b') ch = '\b';
                else if (e == 'f') ch = '\f';
                else if (e == 'n') ch = '\n';
                else if (e == 'r') ch = '\r';
                else if (e == 't') ch = '\t';
                else if (e == 'u') {
                    int code = 0;
                    for (int k = 0; k < 4; k++) {
                        if (c.i >= c.s.length()) die();
                        int h = nibble(c.s.charAt(c.i++));
                        if (h < 0) die();
                        code = (code << 4) | h;
                    }
                    if (code >= 0x80) die();
                    ch = (char) code;
                } else die();
            } else if (ch < 0x20) die();
            sb.append(ch);
        }
        die();
        return "";
    }

    private static void parseV(Cur c) {
        c.skip();
        if (c.i >= c.s.length() || c.s.charAt(c.i) != '1') die();
        c.i++;
        if (c.i < c.s.length()) {
            char n = c.s.charAt(c.i);
            if ((n >= '0' && n <= '9') || n == '.' || n == 'e' || n == 'E' || n == '+' || n == '-') die();
        }
    }

    private static void parseParams(Cur c, Req r) {
        boolean sawMin = false, sawMax = false;
        c.expect('{');
        if (c.take('}')) die();
        for (;;) {
            String key = parseString(c);
            c.expect(':');
            if ("min".equals(key)) {
                if (sawMin) die();
                sawMin = true;
                r.min = parseString(c);
            } else if ("max".equals(key)) {
                if (sawMax) die();
                sawMax = true;
                r.max = parseString(c);
            } else die();
            if (c.take('}')) break;
            c.expect(',');
        }
        if (!sawMin || !sawMax) die();
    }

    private static void parseInput(Cur c, Req r) {
        c.expect('{');
        if (c.take('}')) return;
        for (;;) {
            String key = parseString(c);
            c.expect(':');
            if ("bytes".equals(key)) {
                if (r.sawBytes) die();
                r.sawBytes = true;
                r.bytes = parseString(c);
            } else if ("integer".equals(key)) {
                if (r.sawInteger) die();
                r.sawInteger = true;
                r.integer = parseString(c);
            } else die();
            if (c.take('}')) break;
            c.expect(',');
        }
    }

    private static void parseReq(Cur c, Req r) {
        c.expect('{');
        if (c.take('}')) die();
        for (;;) {
            String key = parseString(c);
            c.expect(':');
            if ("v".equals(key)) {
                if (r.sawV) die();
                r.sawV = true;
                parseV(c);
            } else if ("slot".equals(key)) {
                if (r.sawSlot) die();
                r.sawSlot = true;
                if (!"p03-ranged-int".equals(parseString(c))) die();
            } else if ("op".equals(key)) {
                if (r.sawOp) die();
                r.sawOp = true;
                r.op = parseString(c);
            } else if ("params".equals(key)) {
                if (r.sawParams) die();
                r.sawParams = true;
                parseParams(c, r);
            } else if ("input".equals(key)) {
                if (r.sawInput) die();
                r.sawInput = true;
                parseInput(c, r);
            } else die();
            if (c.take('}')) break;
            c.expect(',');
        }
    }
}
