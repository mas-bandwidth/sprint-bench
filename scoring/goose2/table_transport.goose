// The bridge writes one space-delimited ASCII request. Keep words as byte
// slices so int64 decimal strings and text/bytes hex prefixes arrive intact.
import os;

fn table_read_tokens(line: u8[>..]&, tokens: u8[:][>..]&) {
    if !read_line(line) { exit(1); }
    var start: i64 = 0;
    for i in line.len {
        let c = line[i];
        if c == ' ' {
            if i == start { exit(1); }
            tokens.push(line[start..i]);
            start = i + 1;
        } else if c < 33 || c > 126 {
            exit(1);
        }
    }
    if start == line.len { exit(1); }
    tokens.push(line[start..]);
}

fn table_send_reply(ok: bool, reply: u8[:]) {
    if !ok || reply.len == 0 { exit(1); }
    for c in reply {
        if c < 32 || c > 126 { exit(1); }
    }
    write_stdout(reply);
    write_stdout("\n");
    flush_stdout();
}
