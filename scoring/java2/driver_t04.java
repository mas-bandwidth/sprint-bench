package schema;

// Referee driver for java2 t04-table-strings-bytes. Built as Driver.java beside
// the candidate's slot_t04-table-strings-bytes.java; speaks
// tools/line_bridge.py's token line. The tokens arrive as argv and as a
// matching line on stdin; the reply is the candidate's own line.
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public final class Driver {
    public static void main(String[] args) throws Exception {
        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line = reader.readLine();
        if (line == null || !line.equals(String.join(" ", args))) System.exit(1);
        String reply = T04.run(args);
        if (reply == null || reply.indexOf('\n') >= 0 || reply.indexOf('\r') >= 0) System.exit(1);
        System.out.print(reply + "\n");
        System.out.flush();
    }
}
