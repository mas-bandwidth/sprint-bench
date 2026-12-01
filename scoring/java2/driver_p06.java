package schema;

// Referee driver for java2 p06-strings-bytes. Built as Driver.java beside the
// candidate's slot_p06-strings-bytes.java; speaks tools/line_bridge.py's token line:
//   decode string|bytes MAX HEX   -> "ok BITS PAYLOADHEX" | "refuse REASON"
//   encode string|bytes MAX HEX   -> "ok BITS WIREHEX"    | "refuse REASON"
// It only parses tokens and formats results; every verdict comes from P06.
public final class Driver {
    public static void main(String[] args) {
        if (args.length != 4) die();
        String op = args[0];
        boolean isString;
        if ("string".equals(args[1])) isString = true;
        else if ("bytes".equals(args[1])) isString = false;
        else { die(); return; }
        String m = args[2];
        if (!isDecimal(m) || m.length() > 9) die();
        int max = Integer.parseInt(m);
        byte[] data = hex(args[3]);
        if (data == null) die();
        if ("decode".equals(op)) {
            byte[][] payload = new byte[1][];
            int[] bits = new int[1];
            int rc = P06.decode(isString, max, data, payload, bits);
            if (rc != 0) { refuse(rc); return; }
            if (payload[0] == null) die();
            say("ok " + bits[0] + " " + hexOut(payload[0], payload[0].length));
            return;
        }
        if ("encode".equals(op)) {
            byte[] out = new byte[((data.length + 4 + 7) / 8 + 1) * 8];
            int[] nout = new int[1];
            int[] bits = new int[1];
            int rc = P06.encode(isString, max, data, out, nout, bits);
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
