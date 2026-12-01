package schema;

// Referee driver for java2 p04-floats-compressed. Built as Driver.java beside
// the candidate's slot_p04-floats-compressed.java; speaks tools/line_bridge.py's
// token line:
//   decode float32|float64 HEX                      -> "ok IEEEBITSHEX" | "refuse REASON"
//   encode float32|float64 IEEEBITSHEX              -> "ok BITS HEX"    | "refuse REASON"
//   decode compressed_float MIN MAX RES HEX         -> "ok BITS STEP"   | "refuse REASON"
//   encode compressed_float MIN MAX RES STEP        -> "ok BITS HEX"    | "refuse REASON"
// It only parses tokens and formats results; every verdict comes from P04.
public final class Driver {
    public static void main(String[] args) {
        if (args.length < 3) die();
        String op = args[0];
        String layout = args[1];
        if (!"decode".equals(op) && !"encode".equals(op)) die();
        if ("float32".equals(layout) || "float64".equals(layout)) {
            if (args.length != 3) die();
            boolean f32 = "float32".equals(layout);
            if ("decode".equals(op)) {
                byte[] in = hex(args[2]);
                if (in == null) die();
                if (f32) {
                    int[] bits = new int[1];
                    int rc = P04.decodeFloat32(in, bits);
                    if (rc != 0) { refuse(rc); return; }
                    say("ok " + String.format("%08x", bits[0]));
                } else {
                    long[] bits = new long[1];
                    int rc = P04.decodeFloat64(in, bits);
                    if (rc != 0) { refuse(rc); return; }
                    say("ok " + String.format("%016x", bits[0]));
                }
                return;
            }
            String b = args[2];
            if (b.length() != (f32 ? 8 : 16) || !isHex(b)) die();
            byte[] out = new byte[8];
            int[] nout = new int[1];
            int[] nbits = new int[1];
            int rc = f32 ? P04.encodeFloat32((int) Long.parseLong(b, 16), out, nout, nbits)
                         : P04.encodeFloat64(Long.parseUnsignedLong(b, 16), out, nout, nbits);
            if (rc != 0) { refuse(rc); return; }
            if (nout[0] < 0 || nout[0] > out.length) die();
            say("ok " + nbits[0] + " " + hexOut(out, nout[0]));
            return;
        }
        if ("compressed_float".equals(layout)) {
            if (args.length != 6) die();
            float min, max, res;
            try {
                min = Float.parseFloat(args[2]);
                max = Float.parseFloat(args[3]);
                res = Float.parseFloat(args[4]);
            } catch (NumberFormatException ex) {
                die();
                return;
            }
            if ("decode".equals(op)) {
                byte[] in = hex(args[5]);
                if (in == null) die();
                long[] step = new long[1];
                int[] bits = new int[1];
                int rc = P04.decodeCompressed(min, max, res, in, step, bits);
                if (rc != 0) { refuse(rc); return; }
                say("ok " + bits[0] + " " + Long.toUnsignedString(step[0]));
                return;
            }
            String s = args[5];
            if (!isDecimal(s)) die();
            long step;
            try {
                step = Long.parseLong(s);
            } catch (NumberFormatException ex) {
                refuse(2); // above any steps (at most 4294967040)
                return;
            }
            byte[] out = new byte[8];
            int[] nout = new int[1];
            int[] bits = new int[1];
            int rc = P04.encodeCompressed(min, max, res, step, out, nout, bits);
            if (rc != 0) { refuse(rc); return; }
            if (nout[0] < 0 || nout[0] > out.length) die();
            say("ok " + bits[0] + " " + hexOut(out, nout[0]));
            return;
        }
        die();
    }

    private static String token(int rc) {
        switch (rc) {
            case 1: return "past_end";
            case 2: return "value_out_of_range";
            case 3: return "non_finite_float";
            case 4: return "nonzero_padding";
            case 5: return "trailing_data";
            case 6: return "embedded_nul";
            case 7: return "invalid_utf8";
            default: die(); return "";
        }
    }

    private static void refuse(int rc) {
        say("refuse " + token(rc));
    }

    private static boolean isDecimal(String s) {
        if (s.isEmpty()) return false;
        if (s.length() > 1 && s.charAt(0) == '0') return false;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c < '0' || c > '9') return false;
        }
        return true;
    }

    private static boolean isHex(String s) {
        for (int i = 0; i < s.length(); i++) if (Character.digit(s.charAt(i), 16) < 0) return false;
        return true;
    }

    private static void say(String line) {
        System.out.print(line + "\n");
        System.out.flush();
    }

    private static void die() {
        System.exit(1);
    }

    private static byte[] hex(String s) {
        if ("-".equals(s)) return new byte[0];
        if ((s.length() & 1) != 0) return null;
        byte[] out = new byte[s.length() / 2];
        for (int i = 0; i < out.length; i++) {
            int a = Character.digit(s.charAt(2 * i), 16);
            int b = Character.digit(s.charAt(2 * i + 1), 16);
            if (a < 0 || b < 0) return null;
            out[i] = (byte) ((a << 4) | b);
        }
        return out;
    }

    private static String hexOut(byte[] b, int n) {
        if (n == 0) return "-";
        StringBuilder sb = new StringBuilder(2 * n);
        for (int i = 0; i < n; i++) {
            sb.append(Character.forDigit((b[i] >> 4) & 0xf, 16));
            sb.append(Character.forDigit(b[i] & 0xf, 16));
        }
        return sb.toString();
    }
}
