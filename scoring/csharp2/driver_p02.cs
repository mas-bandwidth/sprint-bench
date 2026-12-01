/* Bridged driver for p02-int-bits (see tools/line_bridge.py). It reads the
   tokens from argv, calls Schema.P02IntBits and prints one reply line.
   Codec refusals come from the candidate and are printed as the standard's
   refusal tokens; a value token that does not fit an unsigned 64-bit integer
   is this driver's own "refuse invalid_value". A malformed
   token line exits 1 with no reply. */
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
            if (args.Length != 3) return 1;
            int[] widths = Widths(args[1]);
            if (widths == null) return 1;
            int total = 0;
            foreach (int w in widths) total += w;
            if (args[0] == "decode")
            {
                byte[] src = Hex(args[2]);
                if (src == null) return 1;
                var values = new ulong[widths.Length];
                var bits = new int[1];
                int rc = P02IntBits.Decode(widths, src, values, bits);
                if (rc != 0) return Refuse(rc);
                var sb = new StringBuilder("ok");
                foreach (ulong v in values) sb.Append(' ').Append(v.ToString(CultureInfo.InvariantCulture));
                return Say(sb.ToString());
            }
            if (args[0] == "encode")
            {
                string[] parts = args[2].Split(',');
                if (parts.Length != widths.Length) return 1;
                var values = new ulong[parts.Length];
                for (int i = 0; i < parts.Length; i++)
                {
                    if (!Dec(parts[i])) return 1;
                    if (!ulong.TryParse(parts[i], NumberStyles.None, CultureInfo.InvariantCulture, out values[i]))
                        return Say("refuse invalid_value");
                }
                var dst = new byte[(total + 7) / 8 + 8];
                var written = new int[1];
                var bits = new int[1];
                int rc = P02IntBits.Encode(widths, values, dst, written, bits);
                if (rc != 0) return Refuse(rc);
                if (written[0] < 0 || written[0] > dst.Length) return 1;
                return Say("ok " + bits[0].ToString(CultureInfo.InvariantCulture) + " " + ToHex(dst, written[0]));
            }
            return 1;
        }

        static int Refuse(int rc)
        {
            if (rc < 0 || rc >= Reasons.Length || Reasons[rc] == null) return 1;
            return Say("refuse " + Reasons[rc]);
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

        static int[] Widths(string s)
        {
            string[] parts = s.Split(',');
            var outw = new int[parts.Length];
            for (int i = 0; i < parts.Length; i++)
            {
                if (!Dec(parts[i]) || parts[i].Length > 3) return null;
                outw[i] = int.Parse(parts[i], CultureInfo.InvariantCulture);
            }
            return outw;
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
