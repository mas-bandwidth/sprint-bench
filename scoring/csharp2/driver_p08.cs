/* Bridged driver for the token slots. It verifies the stdin line matches
   argv, hands the tokens to the candidate's Run and prints its reply. */
using System;
using System.IO;

namespace Schema
{
    public static class Driver
    {
        public static int Main(string[] args)
        {
            string line = Console.In.ReadLine();
            if (line == null || line != string.Join(" ", args)) return 1;
            string reply = P08PacketStructsUnions.Run(args);
            if (reply == null || reply.IndexOf('\n') >= 0 || reply.IndexOf('\r') >= 0) return 1;
            Console.Out.Write(reply + "\n");
            return 0;
        }
    }
}
