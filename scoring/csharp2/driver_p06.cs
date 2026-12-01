/* Bridged driver for p06-strings-bytes (see tools/line_bridge.py). It reads
   the tokens from argv, calls Schema.P06StringsBytes and prints one reply
   line. Every refusal comes from the candidate and is printed as the standard's
   refusal token. A malformed token line
   exits 1 with no reply. */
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
            if (args.Length != 4) return 1;
            string op = args[0], layout = args[1];
            if (layout != "string" && layout != "bytes") return 1;
            bool text = layout == "string";
            if (!Dec(args[2]) || args[2].Length > 9) return 1;
            int max = int.Parse(args[2], CultureInfo.InvariantCulture);
            byte[] input = Hex(args[3]);
            if (input == null) return 1;
            var bits = new int[1];
            if (op == "decode")
            {
                var payload = new byte[1][];
                int rc = P06StringsBytes.Decode(text, max, input, payload, bits);
                if (rc != 0) return Refuse(rc);
                if (payload[0] == null) return 1;
                return Say("ok " + bits[0].ToString(CultureInfo.InvariantCulture) + " " + ToHex(payload[0], payload[0].Length));
            }
            if (op == "encode")
            {
                var dst = new byte[input.Length + 16];
                var written = new int[1];
                int rc = P06StringsBytes.Encode(text, max, input, dst, written, bits);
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
