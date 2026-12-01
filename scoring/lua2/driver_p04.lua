-- Shared prelude of the lua2 bridged drivers (tools/line_bridge.py protocol):
-- arg[1] is the candidate slot file, arg[2..] are the bridge's tokens.
local function fail()
  os.exit(1)
end

local function say(line)
  io.write(line, "\n")
  io.flush()
end

local function refuse(reason)
  say("refuse " .. reason)
end

local function unhex(tok)
  if tok == "-" then return "" end
  if type(tok) ~= "string" or #tok == 0 or #tok % 2 ~= 0 or not tok:match("^[0-9a-f]+$") then fail() end
  return (tok:gsub("..", function(h) return string.char(tonumber(h, 16)) end))
end

local function hexok(s)
  return type(s) == "string" and #s % 2 == 0 and (s == "" or s:match("^[0-9a-f]+$") ~= nil)
end

local function hexarg(s)
  if s == "" then return "-" end
  return s
end

local function tohex(s)
  return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end))
end

-- An unsigned decimal token: the Lua integer with the same 64 bits, or nil
-- when it is above 2^64-1. Anything that is not a decimal is a bad request.
local function parse_u64(tok)
  if type(tok) ~= "string" or not tok:match("^[0-9]+$") or (#tok > 1 and tok:byte(1) == 48) then fail() end
  if #tok > 20 or (#tok == 20 and tok > "18446744073709551615") then return nil end
  local acc = 0
  for i = 1, #tok do acc = acc * 10 + (tok:byte(i) - 48) end
  return acc
end

local function u64str(v)
  if v >= 0 then return string.format("%d", v) end
  local q = (v >> 1) // 5
  return string.format("%d%d", q, v - q * 10)
end

local function isint(v) return math.type(v) == "integer" end

local function load_candidate(names)
  local env = setmetatable({}, { __index = _G })
  local chunk = loadfile(arg[1], "t", env)
  if not chunk then fail() end
  if not pcall(chunk) then fail() end
  for _, n in ipairs(names) do
    if type(env[n]) ~= "function" then fail() end
  end
  return env
end

local function call(fn, ...)
  local r = table.pack(pcall(fn, ...))
  if not r[1] then fail() end
  return table.unpack(r, 2, r.n)
end

-- p04-floats-compressed:
--   decode float32|float64 HEX       -> p04_decode_float32/64(raw)   -> "ok", bits_int | REASON
--   encode float32|float64 BITSHEX   -> p04_encode_float32/64(bits)  -> "ok", hex, bits | REASON
--   decode compressed_float MIN MAX RES HEX  -> p04_decode_compressed(min, max, res, raw)     -> "ok", step, bits | REASON
--   encode compressed_float MIN MAX RES STEP -> p04_encode_compressed(min, max, res, step)    -> "ok", hex, bits | REASON

local function reason_or_fail(kind, allowed)
  if allowed[kind] then refuse(kind); return true end
  return false
end

local function parse_dec(tok)
  if type(tok) ~= "string" or not tok:match("^[-+0-9.eE]+$") then fail() end
  local v = tonumber(tok)
  if v == nil then fail() end
  return v + 0.0
end

local function main()
  local env = load_candidate({ "p04_decode_float32", "p04_encode_float32", "p04_decode_float64",
    "p04_encode_float64", "p04_decode_compressed", "p04_encode_compressed" })
  local op, layout = arg[2], arg[3]
  if layout == "float32" or layout == "float64" then
    if #arg ~= 4 then fail() end
    local width = layout == "float32" and 32 or 64
    local allowed = { non_finite_float = true, past_end = true, trailing_data = true }
    if op == "decode" then
      local fn = width == 32 and env.p04_decode_float32 or env.p04_decode_float64
      local kind, bits = call(fn, unhex(arg[4]))
      if reason_or_fail(kind, allowed) then return end
      if kind ~= "ok" or not isint(bits) then fail() end
      if width == 32 then
        if bits < 0 or bits > 0xFFFFFFFF then fail() end
        return say(string.format("ok %08x", bits))
      end
      return say(string.format("ok %016x", bits))
    elseif op == "encode" then
      local tok = arg[4]
      if not tok:match("^[0-9a-f]+$") or #tok ~= width // 4 then fail() end
      local bits = 0
      for i = 1, #tok do bits = (bits << 4) | tonumber(tok:sub(i, i), 16) end
      local fn = width == 32 and env.p04_encode_float32 or env.p04_encode_float64
      local kind, hex, n = call(fn, bits)
      if reason_or_fail(kind, { non_finite_float = true }) then return end
      if kind ~= "ok" or not hexok(hex) or not isint(n) or n < 0 then fail() end
      return say("ok " .. n .. " " .. hexarg(hex))
    end
    fail()
  elseif layout == "compressed_float" then
    if #arg ~= 7 then fail() end
    local lo, hi, res = parse_dec(arg[4]), parse_dec(arg[5]), parse_dec(arg[6])
    if op == "decode" then
      local kind, step, n = call(env.p04_decode_compressed, lo, hi, res, unhex(arg[7]))
      if reason_or_fail(kind, { value_out_of_range = true, non_finite_float = true, past_end = true,
        trailing_data = true, nonzero_padding = true }) then return end
      if kind ~= "ok" or not isint(step) or step < 0 or not isint(n) or n < 0 then fail() end
      return say("ok " .. n .. " " .. string.format("%d", step))
    elseif op == "encode" then
      local step = parse_u64(arg[7])
      -- a step index that is not even a non-negative Lua integer is above every steps
      if step == nil or step < 0 then return refuse("invalid_value") end
      local kind, hex, n = call(env.p04_encode_compressed, lo, hi, res, step)
      if reason_or_fail(kind, { invalid_value = true }) then return end
      if kind ~= "ok" or not hexok(hex) or not isint(n) or n < 0 then fail() end
      return say("ok " .. n .. " " .. hexarg(hex))
    end
    fail()
  end
  fail()
end

main()
