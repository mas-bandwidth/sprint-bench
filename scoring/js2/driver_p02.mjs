// Trial driver for js2 p02-int-bits: speaks tools/line_bridge.py's token line
// over the candidate's public p02 call surface (p02Encode / p02Decode).
// Usage: node driver.mjs <slot_p02-int-bits.mjs> <op> <widths> <data>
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

const args = process.argv.slice(2);
if (args.length !== 4) fail();
const [slotPath, op, widthsTok, data] = args;

const widths = widthsTok.split(",").map((w) => (/^[1-9][0-9]?$/.test(w) ? Number(w) : 0));
if (widths.some((w) => w < 1 || w > 64)) fail();

let mod;
try {
  mod = await import(pathToFileURL(slotPath).href);
} catch {
  fail();
}

const U64 = (1n << 64n) - 1n;

function call(fn, ...a) {
  if (typeof fn !== "function") fail();
  try {
    return fn(...a);
  } catch {
    fail();
  }
}

if (op === "decode") {
  const got = call(mod.p02Decode, widths, fromHex(data));
  if (Array.isArray(got) && got.length === 1 && ["past_end", "nonzero_padding", "trailing_data"].includes(got[0])) {
    say("refuse " + got[0]);
  } else if (Array.isArray(got) && got.length === 3 && got[0] === "ok" && Array.isArray(got[1]) &&
             got[1].length === widths.length && got[2] === widths.reduce((a, b) => a + b, 0)) {
    const vals = got[1].map((v, i) => {
      let b;
      if (typeof v === "bigint") b = v;
      else if (Number.isSafeInteger(v)) b = BigInt(v);
      else fail();
      if (b < 0n || b >> BigInt(widths[i]) !== 0n) fail();
      return b.toString();
    });
    say("ok " + vals.join(" "));
  } else {
    fail();
  }
} else if (op === "encode") {
  const toks = data.split(",");
  if (toks.length !== widths.length || toks.some((t) => !/^(?:0|[1-9][0-9]*)$/.test(t))) fail();
  const vals = toks.map((t) => BigInt(t));
  if (vals.some((v) => v > U64)) {
    say("refuse value_out_of_range"); // not representable as an unsigned 64-bit value
  } else {
    const got = call(mod.p02Encode, widths, vals);
    if (Array.isArray(got) && got.length === 1 && got[0] === "value_out_of_range") {
      say("refuse value_out_of_range");
    } else if (Array.isArray(got) && got.length === 3 && got[0] === "ok" && typeof got[1] === "string" &&
               /^(?:[0-9a-f]{2})*$/.test(got[1]) && Number.isSafeInteger(got[2]) && got[2] >= 0) {
      say("ok " + got[2] + " " + (got[1] === "" ? "-" : got[1]));
    } else {
      fail();
    }
  }
} else {
  fail();
}
