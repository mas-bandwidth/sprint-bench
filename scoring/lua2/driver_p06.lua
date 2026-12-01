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

-- p06-strings-bytes:
--   decode string|bytes MAX HEX -> p06_decode(layout, max, raw)     -> "ok", payload, bits | REASON
--   encode string|bytes MAX HEX -> p06_encode(layout, max, payload) -> "ok", hex, bits    | REASON
local function main()
  if #arg ~= 5 then fail() end
  local env = load_candidate({ "p06_decode", "p06_encode" })
  local op, layout = arg[2], arg[3]
  if layout ~= "string" and layout ~= "bytes" then fail() end
  local max = parse_u64(arg[4])
  if max == nil or max < 0 then fail() end
  local data = unhex(arg[5])
  if op == "decode" then
    local kind, payload, bits = call(env.p06_decode, layout, max, data)
    local allowed = { value_out_of_range = true, past_end = true, nonzero_padding = true, trailing_data = true }
    if layout == "string" then allowed.embedded_nul = true; allowed.invalid_utf8 = true end
    if allowed[kind] then return refuse(kind) end
    if kind ~= "ok" or type(payload) ~= "string" or not isint(bits) or bits < 0 then fail() end
    return say("ok " .. bits .. " " .. hexarg(tohex(payload)))
  elseif op == "encode" then
    local kind, hex, bits = call(env.p06_encode, layout, max, data)
    local allowed = { invalid_value = true }
    if layout == "string" then allowed.embedded_nul = true; allowed.invalid_utf8 = true end
    if allowed[kind] then return refuse(kind) end
    if kind ~= "ok" or not hexok(hex) or not isint(bits) or bits < 0 then fail() end
    return say("ok " .. bits .. " " .. hexarg(hex))
  end
  fail()
end

main()
