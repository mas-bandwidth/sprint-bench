// Trial driver for js2 p04-floats-compressed: reads the referee's token line
// and calls the candidate's public p04 call surface.
// Usage: node driver.mjs <slot_p04-floats-compressed.mjs> <op> <layout> ...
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

function decimal(tok) {
  if (!/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][-+]?[0-9]+)?$/.test(tok)) fail();
  return Number(tok);
}

function call(fn, ...a) {
  if (typeof fn !== "function") fail();
  try {
    return fn(...a);
  } catch {
    fail();
  }
}

function isRefusal(got, reasons) {
  return Array.isArray(got) && got.length === 1 && reasons.includes(got[0]);
}

function okHex(got, bits) {
  return Array.isArray(got) && got.length === 3 && got[0] === "ok" && typeof got[1] === "string" &&
    /^(?:[0-9a-f]{2})*$/.test(got[1]) && Number.isSafeInteger(got[2]) && got[2] >= 0 &&
    (bits === undefined || got[2] === bits);
}

const args = process.argv.slice(2);
if (args.length < 4) fail();
const [slotPath, op, layout] = args;

let mod;
try {
  mod = await import(pathToFileURL(slotPath).href);
} catch {
  fail();
}

const FLOAT_REASONS = ["non_finite_float", "past_end", "trailing_data"];
const COMPRESSED_REASONS = ["value_out_of_range", "non_finite_float", "past_end", "nonzero_padding", "trailing_data"];

if (layout === "float32" || layout === "float64") {
  if (args.length !== 4) fail();
  const wide = layout === "float64";
  const digits = wide ? 16 : 8;
  if (op === "decode") {
    const got = call(wide ? mod.p04DecodeFloat64 : mod.p04DecodeFloat32, fromHex(args[3]));
    if (isRefusal(got, FLOAT_REASONS)) {
      say("refuse " + got[0]);
    } else if (Array.isArray(got) && got.length === 2 && got[0] === "ok") {
      const v = got[1];
      let b;
      if (wide && typeof v === "bigint") b = v;
      else if (!wide && Number.isSafeInteger(v)) b = BigInt(v);
      else fail();
      if (b < 0n || b >> BigInt(4 * digits) !== 0n) fail();
      say("ok " + b.toString(16).padStart(digits, "0"));
    } else {
      fail();
    }
  } else if (op === "encode") {
    const tok = args[3];
    if (!new RegExp("^[0-9a-f]{" + digits + "}$").test(tok)) fail();
    const pattern = wide ? BigInt("0x" + tok) : Number.parseInt(tok, 16);
    const got = call(wide ? mod.p04EncodeFloat64 : mod.p04EncodeFloat32, pattern);
    if (isRefusal(got, ["non_finite_float"])) {
      say("refuse " + got[0]);
    } else if (okHex(got, wide ? 64 : 32)) {
      say("ok " + got[2] + " " + (got[1] === "" ? "-" : got[1]));
    } else {
      fail();
    }
  } else {
    fail();
  }
} else if (layout === "compressed_float") {
  if (args.length !== 7) fail();
  const min = decimal(args[3]);
  const max = decimal(args[4]);
  const res = decimal(args[5]);
  if (op === "decode") {
    const got = call(mod.p04DecodeCompressed, min, max, res, fromHex(args[6]));
    if (isRefusal(got, COMPRESSED_REASONS)) {
      say("refuse " + got[0]);
    } else if (Array.isArray(got) && got.length === 3 && got[0] === "ok" && Number.isSafeInteger(got[1]) &&
               got[1] >= 0 && Number.isSafeInteger(got[2]) && got[2] >= 0) {
      say("ok " + got[2] + " " + got[1]);
    } else {
      fail();
    }
  } else if (op === "encode") {
    if (!/^(?:0|[1-9][0-9]*)$/.test(args[6])) fail();
    const got = call(mod.p04EncodeCompressed, min, max, res, Number(args[6]));
    if (isRefusal(got, ["value_out_of_range"])) {
      say("refuse " + got[0]);
    } else if (okHex(got)) {
      say("ok " + got[2] + " " + (got[1] === "" ? "-" : got[1]));
    } else {
      fail();
    }
  } else {
    fail();
  }
} else if (layout === "compressed_probe") {
  if (op === "decode") {
    if (args.length !== 4) fail();
    const got = call(mod.p04DecodeCompressedProbe, fromHex(args[3]));
    if (isRefusal(got, ["value_out_of_range", "past_end", "nonzero_padding", "trailing_data"])) {
      say("refuse " + got[0]);
    } else if (Array.isArray(got) && got.length === 4 && got[0] === "ok" &&
               [got[1], got[2], got[3]].every((n) => Number.isSafeInteger(n) && n >= 0)) {
      say("ok " + got[3] + " " + got[1] + " " + got[2]);
    } else {
      fail();
    }
  } else if (op === "encode") {
    if (args.length !== 5 || !args.slice(3).every((t) => /^(?:0|[1-9][0-9]*)$/.test(t))) fail();
    const got = call(mod.p04EncodeCompressedProbe, Number(args[3]), Number(args[4]));
    if (isRefusal(got, ["value_out_of_range"])) {
      say("refuse " + got[0]);
    } else if (okHex(got)) {
      say("ok " + got[2] + " " + (got[1] === "" ? "-" : got[1]));
    } else {
      fail();
    }
  } else {
    fail();
  }
} else {
  fail();
}
