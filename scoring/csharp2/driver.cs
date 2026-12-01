/* Protocol driver for p03-ranged-int. Decode failures become "wire".
   Encode failures become "range". A transport problem exits 1 with no record. */
using System;
using System.Globalization;
using System.IO;
using System.Text;

namespace Schema
{
    public static class Driver
    {
        sealed class Req
        {
            internal string Op = "";
            internal string Min = "";
            internal string Max = "";
            internal string Bytes = "";
            internal string Integer = "";
            internal bool SawV, SawSlot, SawOp, SawParams, SawInput, SawBytes, SawInteger;
        }

        sealed class Cur
        {
            internal readonly string S;
            internal int I;
            internal Cur(string s) { S = s; }
            internal void Skip()
            {
                while (I < S.Length)
                {
                    char c = S[I];
                    if (c != ' ' && c != '\t' && c != '\n' && c != '\r') break;
                    I++;
                }
            }
            internal char Peek()
            {
                Skip();
                if (I >= S.Length) Die();
                return S[I];
            }
            internal void Expect(char c)
            {
                if (Peek() != c) Die();
                I++;
            }
            internal bool Take(char c)
            {
                if (I < S.Length) Skip();
                if (I < S.Length && S[I] == c) { I++; return true; }
                return false;
            }
        }

        public static void Main()
        {
            byte[] raw = ReadStdin();
            if (raw.Length == 0 || raw[raw.Length - 1] != (byte)'\n') Die();
            for (int i = 0; i < raw.Length - 1; i++) if (raw[i] == (byte)'\n') Die();
            string text;
            try
            {
                text = new UTF8Encoding(false, true).GetString(raw, 0, raw.Length - 1);
            }
            catch (DecoderFallbackException)
            {
                Die();
                return;
            }
            var req = new Req();
            var c = new Cur(text);
            ParseReq(c, req);
            c.Skip();
            if (c.I != c.S.Length || !req.SawV || !req.SawSlot || !req.SawOp || !req.SawParams || !req.SawInput) Die();
            long lo, hi;
            try
            {
                lo = ParseI64(req.Min);
                hi = ParseI64(req.Max);
            }
            catch (FormatException)
            {
                Die();
                return;
            }
            if (req.Op == "decode")
            {
                if (!req.SawBytes || req.SawInteger) Die();
                byte[] data;
                try { data = Hex(req.Bytes); }
                catch (FormatException) { SayWire(); return; }
                var value = new long[1];
                var bits = new int[1];
                if (P03RangedInt.Decode(lo, hi, data, value, bits) != 0) { SayWire(); return; }
                SayInt(value[0], bits[0]);
                return;
            }
            if (req.Op == "encode")
            {
                if (!req.SawInteger || req.SawBytes) Die();
                long value;
                try { value = ParseI64(req.Integer); }
                catch (FormatException) { SayRange(); return; }
                var destination = new byte[8];
                var written = new int[1];
                var bits = new int[1];
                if (P03RangedInt.Encode(lo, hi, value, destination, written, bits) != 0) { SayRange(); return; }
                if (written[0] < 0 || written[0] > destination.Length) Die();
                SayBytes(destination, written[0], bits[0]);
                return;
            }
            Die();
        }

        static byte[] ReadStdin()
        {
            using (var ms = new MemoryStream())
            {
                byte[] buf = new byte[8192];
                Stream stdin = Console.OpenStandardInput();
                int n;
                while ((n = stdin.Read(buf, 0, buf.Length)) > 0) ms.Write(buf, 0, n);
                return ms.ToArray();
            }
        }

        static void Die()
        {
            Environment.Exit(1);
            throw new InvalidOperationException("exit");
        }

        static void SayWire() { Console.Out.Write("{\"ok\":false,\"reason\":\"wire\"}\n"); Console.Out.Flush(); }
        static void SayRange() { Console.Out.Write("{\"ok\":false,\"reason\":\"range\"}\n"); Console.Out.Flush(); }

        static void SayInt(long v, int bits)
        {
            Console.Out.Write("{\"ok\":true,\"value\":{\"integer\":\"" + v.ToString(CultureInfo.InvariantCulture) + "\",\"bits\":" + bits.ToString(CultureInfo.InvariantCulture) + "}}\n");
            Console.Out.Flush();
        }

        static void SayBytes(byte[] b, int n, int bits)
        {
            var sb = new StringBuilder();
            sb.Append("{\"ok\":true,\"value\":{\"bytes\":\"");
            const string hex = "0123456789abcdef";
            for (int i = 0; i < n; i++)
            {
                int u = b[i] & 0xff;
                sb.Append(hex[u >> 4]);
                sb.Append(hex[u & 0xf]);
            }
            sb.Append("\",\"bits\":").Append(bits.ToString(CultureInfo.InvariantCulture)).Append("}}\n");
            Console.Out.Write(sb.ToString());
            Console.Out.Flush();
        }

        static long ParseI64(string s)
        {
            if (s.Length == 0) throw new FormatException();
            int i = 0;
            bool neg = false;
            if (s[0] == '-')
            {
                neg = true;
                i++;
                if (i == s.Length) throw new FormatException();
            }
            if (s[i] == '0' && i + 1 != s.Length) throw new FormatException();
            long acc = 0;
            for (; i < s.Length; i++)
            {
                char ch = s[i];
                if (ch < '0' || ch > '9') throw new FormatException();
                int d = ch - '0';
                if (neg)
                {
                    if (acc < (long.MinValue + d) / 10) throw new FormatException();
                    acc = acc * 10 - d;
                }
                else
                {
                    if (acc > (long.MaxValue - d) / 10) throw new FormatException();
                    acc = acc * 10 + d;
                }
            }
            return acc;
        }

        static byte[] Hex(string s)
        {
            if ((s.Length & 1) != 0) throw new FormatException();
            byte[] outb = new byte[s.Length / 2];
            for (int i = 0; i < s.Length; i += 2)
            {
                int a = Nibble(s[i]);
                int b = Nibble(s[i + 1]);
                if (a < 0 || b < 0) throw new FormatException();
                outb[i / 2] = (byte)((a << 4) | b);
            }
            return outb;
        }

        static int Nibble(char c)
        {
            if (c >= '0' && c <= '9') return c - '0';
            if (c >= 'a' && c <= 'f') return c - 'a' + 10;
            if (c >= 'A' && c <= 'F') return c - 'A' + 10;
            return -1;
        }

        static string ParseString(Cur c)
        {
            c.Expect('"');
            var sb = new StringBuilder();
            while (c.I < c.S.Length)
            {
                char ch = c.S[c.I++];
                if (ch == '"') return sb.ToString();
                if (ch == '\\')
                {
                    if (c.I >= c.S.Length) Die();
                    char e = c.S[c.I++];
                    if (e == '"' || e == '\\' || e == '/') ch = e;
                    else if (e == 'b') ch = '\b';
                    else if (e == 'f') ch = '\f';
                    else if (e == 'n') ch = '\n';
                    else if (e == 'r') ch = '\r';
                    else if (e == 't') ch = '\t';
                    else if (e == 'u')
                    {
                        int code = 0;
                        for (int k = 0; k < 4; k++)
                        {
                            if (c.I >= c.S.Length) Die();
                            int h = Nibble(c.S[c.I++]);
                            if (h < 0) Die();
                            code = (code << 4) | h;
                        }
                        if (code >= 0x80) Die();
                        ch = (char)code;
                    }
                    else Die();
                }
                else if (ch < 0x20) Die();
                sb.Append(ch);
            }
            Die();
            throw new InvalidOperationException("exit");
        }

        static void ParseV(Cur c)
        {
            c.Skip();
            if (c.I >= c.S.Length || c.S[c.I] != '1') Die();
            c.I++;
            if (c.I < c.S.Length)
            {
                char n = c.S[c.I];
                if ((n >= '0' && n <= '9') || n == '.' || n == 'e' || n == 'E' || n == '+' || n == '-') Die();
            }
        }

        static void ParseParams(Cur c, Req r)
        {
            bool sawMin = false, sawMax = false;
            c.Expect('{');
            if (c.Take('}')) Die();
            for (;;)
            {
                string key = ParseString(c);
                c.Expect(':');
                if (key == "min")
                {
                    if (sawMin) Die();
                    sawMin = true;
                    r.Min = ParseString(c);
                }
                else if (key == "max")
                {
                    if (sawMax) Die();
                    sawMax = true;
                    r.Max = ParseString(c);
                }
                else Die();
                if (c.Take('}')) break;
                c.Expect(',');
            }
            if (!sawMin || !sawMax) Die();
        }

        static void ParseInput(Cur c, Req r)
        {
            c.Expect('{');
            if (c.Take('}')) return;
            for (;;)
            {
                string key = ParseString(c);
                c.Expect(':');
                if (key == "bytes")
                {
                    if (r.SawBytes) Die();
                    r.SawBytes = true;
                    r.Bytes = ParseString(c);
                }
                else if (key == "integer")
                {
                    if (r.SawInteger) Die();
                    r.SawInteger = true;
                    r.Integer = ParseString(c);
                }
                else Die();
                if (c.Take('}')) break;
                c.Expect(',');
            }
        }

        static void ParseReq(Cur c, Req r)
        {
            c.Expect('{');
            if (c.Take('}')) Die();
            for (;;)
            {
                string key = ParseString(c);
                c.Expect(':');
                if (key == "v")
                {
                    if (r.SawV) Die();
                    r.SawV = true;
                    ParseV(c);
                }
                else if (key == "slot")
                {
                    if (r.SawSlot) Die();
                    r.SawSlot = true;
                    if (ParseString(c) != "p03-ranged-int") Die();
                }
                else if (key == "op")
                {
                    if (r.SawOp) Die();
                    r.SawOp = true;
                    r.Op = ParseString(c);
                }
                else if (key == "params")
                {
                    if (r.SawParams) Die();
                    r.SawParams = true;
                    ParseParams(c, r);
                }
                else if (key == "input")
                {
                    if (r.SawInput) Die();
                    r.SawInput = true;
                    ParseInput(c, r);
                }
                else Die();
                if (c.Take('}')) break;
                c.Expect(',');
            }
        }
    }
}
