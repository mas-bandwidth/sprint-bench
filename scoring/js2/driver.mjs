import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

function fail() {
  process.exit(1);
}

function keysExact(obj, keys) {
  if (obj === null || typeof obj !== "object" || Array.isArray(obj)) return false;
  const got = Object.keys(obj);
  return got.length === keys.length && keys.every((key) => Object.hasOwn(obj, key));
}

function parseBigInt(text) {
  if (typeof text !== "string" || !/^-?(?:0|[1-9][0-9]*)$/.test(text)) return null;
  return BigInt(text);
}

function loads(text) {
  if (/\b(?:Infinity|NaN)\b/.test(text)) fail();
  try {
    return JSON.parse(text);
  } catch {
    fail();
  }
}

function fromHex(text) {
  if (typeof text !== "string" || text.length % 2 || /[^0-9a-fA-F]/.test(text)) return null;
  const out = new Uint8Array(text.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = Number.parseInt(text.slice(i * 2, i * 2 + 2), 16);
  return out;
}

function bitsOf(value) {
  if (typeof value === "bigint") {
    if (value < 0n || value > 0xffffffffn) return null;
    return Number(value);
  }
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) return null;
  return value;
}

function write(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

const slotPath = process.argv[2];
if (process.argv.length !== 3 || typeof slotPath !== "string" || slotPath === "") fail();

let mod;
try {
  mod = await import(pathToFileURL(slotPath).href);
} catch {
  fail();
}
if (typeof mod.encode !== "function" || typeof mod.decode !== "function") fail();

const raw = readFileSync(0);
if (raw.length === 0 || raw[raw.length - 1] !== 0x0a || raw.indexOf(0x0a) !== raw.length - 1) fail();
let text;
try {
  text = new TextDecoder("utf-8", { fatal: true }).decode(raw);
} catch {
  fail();
}
const req = loads(text);
if (!keysExact(req, ["v", "slot", "op", "params", "input"])) fail();
if (req.v !== 1 || req.slot !== "p03-ranged-int") fail();
if (!keysExact(req.params, ["min", "max"])) fail();
const inputKeys = req.op === "decode" ? ["bytes"] : req.op === "encode" ? ["integer"] : [];
if (!keysExact(req.input, inputKeys)) fail();
const lo = parseBigInt(req.params.min);
const hi = parseBigInt(req.params.max);
if (lo === null || hi === null) fail();

if (req.op === "decode") {
  const bytes = fromHex(req.input.bytes);
  if (bytes === null) {
    write({ ok: false, reason: "wire" });
  } else {
    let got;
    try {
      got = mod.decode(lo, hi, bytes);
    } catch {
      fail();
    }
    const bits = Array.isArray(got) ? bitsOf(got[2]) : null;
    if (Array.isArray(got) && got.length === 1 && got[0] === "wire") {
      write({ ok: false, reason: "wire" });
    } else if (Array.isArray(got) && got.length === 3 && got[0] === "ok" && typeof got[1] === "bigint" && bits !== null) {
      write({ ok: true, value: { integer: got[1].toString(), bits } });
    } else {
      fail();
    }
  }
} else if (req.op === "encode") {
  const value = parseBigInt(req.input.integer);
  if (value === null) {
    write({ ok: false, reason: "range" });
  } else {
    let got;
    try {
      got = mod.encode(lo, hi, value);
    } catch {
      fail();
    }
    const bits = Array.isArray(got) ? bitsOf(got[2]) : null;
    if (Array.isArray(got) && got.length === 1 && got[0] === "range") {
      write({ ok: false, reason: "range" });
    } else if (
      Array.isArray(got) && got.length === 3 && got[0] === "ok" &&
      typeof got[1] === "string" && /^[0-9a-f]*$/.test(got[1]) && bits !== null
    ) {
      write({ ok: true, value: { bytes: got[1], bits } });
    } else {
      fail();
    }
  }
} else {
  fail();
}
