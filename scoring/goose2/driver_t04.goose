import .t04;
import .table_transport;

fn main() {
    var line: u8[>..] = [];
    var tokens: u8[:][>..] = [];
    table_read_tokens(line, tokens);
    var reply: u8[>..] = [];
    let ok = t04_run(tokens[..], reply);
    table_send_reply(ok, reply[..]);
}
