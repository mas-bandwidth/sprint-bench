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

-- p02-int-bits:
--   decode WIDTHS HEX          -> p02_decode(widths, raw)    -> "ok", {v1..vn} | "past_end" | "nonzero_padding" | "trailing_data"
--   encode WIDTHS V1,...,Vn    -> p02_encode(widths, values) -> "ok", hex, bits | "invalid_value"
local function main()
  if #arg ~= 4 then fail() end
  local env = load_candidate({ "p02_decode", "p02_encode" })
  local op, wtok, data = arg[2], arg[3], arg[4]
  local widths = {}
  for w in (wtok .. ","):gmatch("([^,]*),") do
    if not w:match("^[1-9][0-9]?$") then fail() end
    local n = tonumber(w)
    if n < 1 or n > 64 then fail() end
    widths[#widths + 1] = n
  end
  if #widths == 0 then fail() end
  if op == "decode" then
    local kind, values = call(env.p02_decode, widths, unhex(data))
    if kind == "past_end" or kind == "nonzero_padding" or kind == "trailing_data" then return refuse(kind) end
    if kind ~= "ok" or type(values) ~= "table" or #values ~= #widths then fail() end
    local out = {}
    for i = 1, #widths do
      if not isint(values[i]) then fail() end
      out[i] = u64str(values[i])
    end
    return say("ok " .. table.concat(out, " "))
  elseif op == "encode" then
    local values = {}
    for v in (data .. ","):gmatch("([^,]*),") do
      local x = parse_u64(v)
      if x == nil then return refuse("invalid_value") end
      values[#values + 1] = x
    end
    if #values ~= #widths then fail() end
    local kind, hex, bits = call(env.p02_encode, widths, values)
    if kind == "invalid_value" then return refuse("invalid_value") end
    if kind ~= "ok" or not hexok(hex) or not isint(bits) or bits < 0 then fail() end
    return say("ok " .. bits .. " " .. hexarg(hex))
  end
  fail()
end

main()
