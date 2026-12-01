// Trial driver for js2 p08-packet-structs-unions: speaks tools/line_bridge.py's token line
// over the candidate's public p08Run call surface.
// Usage: node driver.mjs <slot_p08-packet-structs-unions.mjs> <tokens...>
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";

function fail() {
  process.exit(1);
}

const args = process.argv.slice(2);
if (args.length < 1) fail();
const [slotPath, ...tokens] = args;

let line;
try {
  line = readFileSync(0, "utf8").replace(/\n$/, "");
} catch {
  fail();
}
if (line !== tokens.join(" ")) fail();

let mod;
try {
  mod = await import(pathToFileURL(slotPath).href);
} catch {
  fail();
}

if (typeof mod.p08Run !== "function") fail();
let reply;
try {
  reply = mod.p08Run(tokens);
} catch {
  fail();
}
if (typeof reply !== "string" || reply.includes("\n") || reply.includes("\r")) fail();
process.stdout.write(reply + "\n");
