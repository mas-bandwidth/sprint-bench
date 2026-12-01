/* Bridged driver for p04-floats-compressed (see tools/line_bridge.py). It
   reads the tokens from argv, calls Schema.P04FloatsCompressed and prints one
   reply line. Every refusal reason comes from the candidate, printed as the
   standard's refusal tokens, except that a STEP token above 2^64-1 cannot be
   represented and is refused here as invalid_value. A malformed token line exits 1 with no reply. */
using System;
using System.Globalization;
using System.Text;

namespace Schema
{
    public static class Driver
    {
        static readonly string[] Reasons = { null, "past_end", "nonzero_padding", "trailing_data", "value_out_of_range", "invalid_value", "non_finite_float", "embedded_nul", "invalid_utf8" };

        public static int Main(string[] args)
        {
            if (args.Length < 3) return 1;
            string op = args[0], layout = args[1];
            var written = new int[1];
            var bits = new int[1];
            if (layout == "float32" || layout == "float64")
            {
                if (args.Length != 3) return 1;
                bool wide = layout == "float64";
                if (op == "decode")
                {
                    byte[] src = Hex(args[2]);
                    if (src == null) return 1;
                    int rc;
                    string pattern;
                    if (wide)
                    {
                        var p = new ulong[1];
                        rc = P04FloatsCompressed.DecodeFloat64(src, p, bits);
                        pattern = p[0].ToString("x16", CultureInfo.InvariantCulture);
                    }
                    else
                    {
                        var p = new uint[1];
                        rc = P04FloatsCompressed.DecodeFloat32(src, p, bits);
                        pattern = p[0].ToString("x8", CultureInfo.InvariantCulture);
                    }
                    if (rc != 0) return Refuse(rc);
                    return Say("ok " + pattern);
                }
                if (op == "encode")
                {
                    string t = args[2];
                    if (t.Length != (wide ? 16 : 8) || Hex(t) == null) return 1;
                    ulong pattern = ulong.Parse(t, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture);
                    var dst = new byte[16];
                    int rc = wide ? P04FloatsCompressed.EncodeFloat64(pattern, dst, written, bits)
                                  : P04FloatsCompressed.EncodeFloat32((uint)pattern, dst, written, bits);
                    if (rc != 0) return Refuse(rc);
                    return Bytes(dst, written[0], bits[0]);
                }
                return 1;
            }
            if (layout == "compressed_float")
            {
                if (args.Length != 6) return 1;
                float min, max, res;
                if (!Num(args[2], out min) || !Num(args[3], out max) || !Num(args[4], out res)) return 1;
                if (op == "decode")
                {
                    byte[] src = Hex(args[5]);
                    if (src == null) return 1;
                    var step = new ulong[1];
                    int rc = P04FloatsCompressed.DecodeCompressed(min, max, res, src, step, bits);
                    if (rc != 0) return Refuse(rc);
                    return Say("ok " + bits[0].ToString(CultureInfo.InvariantCulture) + " " + step[0].ToString(CultureInfo.InvariantCulture));
                }
                if (op == "encode")
                {
                    if (!Dec(args[5])) return 1;
                    ulong step;
                    if (!ulong.TryParse(args[5], NumberStyles.None, CultureInfo.InvariantCulture, out step))
                        return Say("refuse invalid_value");
                    var dst = new byte[16];
                    int rc = P04FloatsCompressed.EncodeCompressed(min, max, res, step, dst, written, bits);
                    if (rc != 0) return Refuse(rc);
                    return Bytes(dst, written[0], bits[0]);
                }
            }
            return 1;
        }

        static int Refuse(int rc)
        {
            if (rc < 0 || rc >= Reasons.Length || Reasons[rc] == null) return 1;
            return Say("refuse " + Reasons[rc]);
        }

        static int Bytes(byte[] dst, int n, int bits)
        {
            if (n < 0 || n > dst.Length) return 1;
            return Say("ok " + bits.ToString(CultureInfo.InvariantCulture) + " " + ToHex(dst, n));
        }

        static bool Num(string s, out float f)
        {
            f = 0;
            if (s.Length == 0) return false;
            foreach (char c in s) if (!((c >= '0' && c <= '9') || c == '-' || c == '.' || c == 'e' || c == 'E' || c == '+')) return false;
            return float.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out f);
        }

        static int Say(string line)
        {
            Console.Out.Write(line + "\n");
            Console.Out.Flush();
            return 0;
        }

        static bool Dec(string s)
        {
            if (s.Length == 0 || (s[0] == '0' && s.Length > 1)) return false;
            foreach (char c in s) if (c < '0' || c > '9') return false;
            return true;
        }

        static byte[] Hex(string s)
        {
            if (s == "-") return new byte[0];
            if (s.Length == 0 || (s.Length & 1) != 0) return null;
            var b = new byte[s.Length / 2];
            for (int i = 0; i < s.Length; i += 2)
            {
                int hi = Nib(s[i]), lo = Nib(s[i + 1]);
                if (hi < 0 || lo < 0) return null;
                b[i / 2] = (byte)((hi << 4) | lo);
            }
            return b;
        }

        static int Nib(char c)
        {
            if (c >= '0' && c <= '9') return c - '0';
            if (c >= 'a' && c <= 'f') return c - 'a' + 10;
            return -1;
        }

        static string ToHex(byte[] b, int n)
        {
            if (n == 0) return "-";
            const string digits = "0123456789abcdef";
            var sb = new StringBuilder(2 * n);
            for (int i = 0; i < n; i++) { sb.Append(digits[b[i] >> 4]); sb.Append(digits[b[i] & 15]); }
            return sb.ToString();
        }
    }
}
