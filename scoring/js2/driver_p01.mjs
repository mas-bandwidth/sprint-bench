// Trial driver for js2 p01-const-enum-flags: speaks tools/line_bridge.py's token line
// over the candidate's public p01Run call surface.
// Usage: node driver.mjs <slot_p01-const-enum-flags.mjs> <tokens...>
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

if (typeof mod.p01Run !== "function") fail();
let reply;
try {
  reply = mod.p01Run(tokens);
} catch {
  fail();
}
if (typeof reply !== "string" || reply.includes("\n") || reply.includes("\r")) fail();
process.stdout.write(reply + "\n");
