import .t04;
import goose2;
import .table_transport;

fn t04_driver_module(s: u8[:]) -> bool {
    let marker = "@module";
    if s.len != marker.len { return false; }
    for i in s.len { if s[i] != marker[i] { return false; } }
    return true;
}

fn main() {
    var line: u8[>..] = [];
    var tokens: u8[:][>..] = [];
    table_read_tokens(line, tokens);
    var reply: u8[>..] = [];
    var ok = false;
    if tokens.len > 0 && t04_driver_module(tokens[0]) {
        ok = goose2::t04_run(tokens[1..], reply);
    } else {
        ok = t04_run(tokens[..], reply);
    }
    table_send_reply(ok, reply[..]);
}
