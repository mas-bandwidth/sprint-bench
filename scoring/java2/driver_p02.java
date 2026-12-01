package schema;

// Referee driver for java2 p02-int-bits. Built as Driver.java beside the
// candidate's slot_p02-int-bits.java; speaks tools/line_bridge.py's token line:
//   decode WIDTHS HEX          -> "ok V1 ... Vn" | "refuse past_end|nonzero_padding|trailing_data"
//   encode WIDTHS V1,...,Vn    -> "ok BITS HEX"  | "refuse value_out_of_range"
// It only parses tokens and formats results; every verdict comes from P02.
public final class Driver {
    public static void main(String[] args) {
        if (args.length != 3) die();
        int[] widths = parseWidths(args[1]);
        if ("decode".equals(args[0])) {
            byte[] in = hex(args[2]);
            if (in == null) die();
            long[] values = new long[widths.length];
            int rc = P02.decode(widths, in, values);
            if (rc != 0) { refuse(rc); return; }
            StringBuilder sb = new StringBuilder("ok");
            for (long v : values) sb.append(' ').append(Long.toUnsignedString(v));
            say(sb.toString());
            return;
        }
        if ("encode".equals(args[0])) {
            String[] parts = args[2].split(",", -1);
            if (parts.length != widths.length) die();
            long[] values = new long[parts.length];
            for (int i = 0; i < parts.length; i++) {
                String p = parts[i];
                if (!isDecimal(p)) die();
                try {
                    values[i] = Long.parseUnsignedLong(p);
                } catch (NumberFormatException ex) {
                    refuse(2); // not representable as an unsigned 64-bit value
                    return;
                }
            }
            long total = 0;
            for (int w : widths) total += w;
            byte[] out = new byte[(int) Math.max(8, ((total + 63) / 64) * 8)];
            int[] nout = new int[1];
            int[] bits = new int[1];
            int rc = P02.encode(widths, values, out, nout, bits);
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

    private static int[] parseWidths(String s) {
        String[] parts = s.split(",", -1);
        int[] w = new int[parts.length];
        for (int i = 0; i < parts.length; i++) {
            if (!isDecimal(parts[i]) || parts[i].length() > 3) die();
            w[i] = Integer.parseInt(parts[i]);
        }
        return w;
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
