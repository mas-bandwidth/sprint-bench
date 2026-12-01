// Trial driver for js2 p06-strings-bytes: speaks tools/line_bridge.py's token
// line over the candidate's public p06 call surface (p06Encode / p06Decode).
// Usage: node driver.mjs <slot_p06-strings-bytes.mjs> <op> <layout> <max> <hex>
import { pathToFileURL } from "node:url";

function fail() {
  process.exit(1);
}

function say(line) {
  process.stdout.write(line + "\n");
}

function fromHex(tok) {
  if (tok === "-") return new Uint8Array(0);
  if (!/^(?:[0-9a-f]{2})+$/.test(tok)) fail();
  const out = new Uint8Array(tok.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = Number.parseInt(tok.slice(2 * i, 2 * i + 2), 16);
  return out;
}

function toHex(bytes) {
  let s = "";
  for (const b of bytes) {
    if (!Number.isInteger(b) || b < 0 || b > 255) fail();
    s += b.toString(16).padStart(2, "0");
  }
  return s;
}

function call(fn, ...a) {
  if (typeof fn !== "function") fail();
  try {
    return fn(...a);
  } catch {
    fail();
  }
}

const args = process.argv.slice(2);
if (args.length !== 5) fail();
const [slotPath, op, layout, maxTok, data] = args;
if (layout !== "string" && layout !== "bytes") fail();
if (!/^(?:0|[1-9][0-9]*)$/.test(maxTok)) fail();
const max = Number(maxTok);
if (!Number.isSafeInteger(max)) fail();

let mod;
try {
  mod = await import(pathToFileURL(slotPath).href);
} catch {
  fail();
}

const TEXT = layout === "string" ? ["embedded_nul", "invalid_utf8"] : [];
const REASONS = op === "decode"
  ? ["value_out_of_range", ...TEXT, "past_end", "nonzero_padding", "trailing_data"]
  : ["value_out_of_range", ...TEXT];

const fn = op === "decode" ? mod.p06Decode : op === "encode" ? mod.p06Encode : fail();
const got = call(fn, layout, max, fromHex(data));
const bitsOk = (v) => Number.isSafeInteger(v) && v >= 0;
if (Array.isArray(got) && got.length === 1 && REASONS.includes(got[0])) {
  say("refuse " + got[0]);
} else if (op === "decode" && Array.isArray(got) && got.length === 3 && got[0] === "ok" &&
           got[1] instanceof Uint8Array && bitsOk(got[2])) {
  const hex = toHex(got[1]);
  say("ok " + got[2] + " " + (hex === "" ? "-" : hex));
} else if (op === "encode" && Array.isArray(got) && got.length === 3 && got[0] === "ok" &&
           typeof got[1] === "string" && /^(?:[0-9a-f]{2})*$/.test(got[1]) && bitsOk(got[2])) {
  say("ok " + got[2] + " " + (got[1] === "" ? "-" : got[1]));
} else {
  fail();
}
