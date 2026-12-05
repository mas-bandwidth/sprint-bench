local function fail()
  os.exit(1)
end

local function parse_i64(s)
  if type(s) ~= "string" or s == "" then return nil end
  local neg = false
  local digits = s
  if s:byte(1) == 45 then
    neg = true
    digits = s:sub(2)
  end
  if not digits:match("^[0-9]+$") then return nil end
  if #digits > 1 and digits:byte(1) == 48 then return nil end
  local limit = neg and "9223372036854775808" or "9223372036854775807"
  if #digits > #limit or (#digits == #limit and digits > limit) then return nil end
  if neg and digits == "9223372036854775808" then return 1 << 63 end
  local acc = 0
  for i = 1, #digits do
    acc = acc * 10 + (digits:byte(i) - 48)
  end
  if neg then acc = -acc end
  return acc
end

local function skip(s, i)
  local n = #s
  while i <= n do
    local c = s:byte(i)
    if c ~= 32 and c ~= 9 and c ~= 10 and c ~= 13 then break end
    i = i + 1
  end
  return i
end

local parse_value

local function parse_string(s, i)
  if s:byte(i) ~= 34 then return nil end
  i = i + 1
  local parts = {}
  local n = #s
  while i <= n do
    local c = s:byte(i)
    if c == 34 then return table.concat(parts), i + 1 end
    if c < 32 then return nil end
    if c == 92 then
      local e = s:byte(i + 1)
      if not e then return nil end
      if e == 34 or e == 92 or e == 47 then
        parts[#parts + 1] = string.char(e)
        i = i + 2
      elseif e == 98 then parts[#parts + 1] = "\b"; i = i + 2
      elseif e == 102 then parts[#parts + 1] = "\f"; i = i + 2
      elseif e == 110 then parts[#parts + 1] = "\n"; i = i + 2
      elseif e == 114 then parts[#parts + 1] = "\r"; i = i + 2
      elseif e == 116 then parts[#parts + 1] = "\t"; i = i + 2
      elseif e == 117 then
        local hex = s:sub(i + 2, i + 5)
        if #hex ~= 4 or not hex:match("^[0-9a-fA-F]+$") then return nil end
        local code = tonumber(hex, 16)
        if not code or code >= 128 then return nil end
        parts[#parts + 1] = string.char(code)
        i = i + 6
      else
        return nil
      end
    else
      parts[#parts + 1] = string.char(c)
      i = i + 1
    end
  end
  return nil
end

local function parse_number(s, i)
  local start = i
  if s:byte(i) == 45 then i = i + 1 end
  if i > #s or s:byte(i) < 48 or s:byte(i) > 57 then return nil end
  if s:byte(i) == 48 then
    i = i + 1
  else
    while i <= #s and s:byte(i) >= 48 and s:byte(i) <= 57 do i = i + 1 end
  end
  local c = s:byte(i)
  if c == 46 or c == 101 or c == 69 or c == 43 or c == 45 then return nil end
  local n = parse_i64(s:sub(start, i - 1))
  if n == nil then return nil end
  return n, i
end

local function parse_object(s, i)
  i = skip(s, i + 1)
  local obj, seen, count = {}, {}, 0
  if s:byte(i) == 125 then return obj, i + 1 end
  while true do
    i = skip(s, i)
    local key
    key, i = parse_string(s, i)
    if not key or seen[key] then return nil end
    seen[key] = true
    count = count + 1
    i = skip(s, i)
    if s:byte(i) ~= 58 then return nil end
    i = skip(s, i + 1)
    local val
    val, i = parse_value(s, i)
    if i == nil then return nil end
    obj[key] = val
    i = skip(s, i)
    local c = s:byte(i)
    if c == 125 then
      obj.__n = count
      return obj, i + 1
    end
    if c ~= 44 then return nil end
    i = i + 1
  end
end

parse_value = function(s, i)
  i = skip(s, i)
  local c = s:byte(i)
  if c == 123 then return parse_object(s, i) end
  if c == 34 then return parse_string(s, i) end
  if c == 45 or (c and c >= 48 and c <= 57) then return parse_number(s, i) end
  return nil
end

local function keycount(obj, n)
  return type(obj) == "table" and obj.__n == n
end

local function unhex(h)
  if type(h) ~= "string" or #h % 2 ~= 0 then return nil end
  local function nib(c)
    if c >= 48 and c <= 57 then return c - 48 end
    if c >= 97 and c <= 102 then return c - 87 end
    if c >= 65 and c <= 70 then return c - 55 end
    return nil
  end
  local out = {}
  for i = 1, #h, 2 do
    local hi = nib(h:byte(i))
    local lo = nib(h:byte(i + 1))
    if not hi or not lo then return nil end
    out[#out + 1] = string.char(hi * 16 + lo)
  end
  return table.concat(out)
end

local function say(line)
  io.write(line)
  io.flush()
end

-- A comma-separated list of decimal 64-bit integers ("a,b,c"), or nil.
local function parse_list(s)
  if type(s) ~= "string" or s == "" then return nil end
  local out = {}
  for item in (s .. ","):gmatch("([^,]*),") do
    local v = parse_i64(item)
    if v == nil then return nil end
    out[#out + 1] = v
  end
  return out
end

-- "lo:hi,lo:hi,...": the fields of one packet in declaration order, or nil.
local function parse_ranges(s)
  if type(s) ~= "string" or s == "" then return nil end
  local out = {}
  for item in (s .. ","):gmatch("([^,]*),") do
    local a, b = item:match("^(-?[0-9]+):(-?[0-9]+)$")
    if not a then return nil end
    local lo, hi = parse_i64(a), parse_i64(b)
    if lo == nil or hi == nil then return nil end
    out[#out + 1] = {lo, hi}
  end
  return out
end

local function slurp(path)
  local f = io.open(path, "rb")
  if not f then return nil end
  local data = f:read("a")
  f:close()
  return data
end

-- The assembled runtime module: the tree's runtimeLua (runtime.go, outside the
-- card's PATHS) with the candidate slot file spliced in just before the final
-- `return M`, as buildRuntime() does. A runtime.go that cannot be read is the
-- trial's fault (exit 127, never a wrong answer); a slot file that breaks the
-- assembled module is the candidate's.
local function assembled(slot_path)
  local go = slurp("../internal/codegen/lua2/runtime.go")
  local base = go and go:match("const runtimeLua = `(.-)`")
  local cut
  if base then
    local from = 1
    while true do
      local at = base:find("return M", from, true)
      if not at then break end
      cut = at
      from = at + 1
    end
  end
  if not cut then os.exit(127) end
  local slot = slurp(slot_path)
  if not slot then fail() end
  local env = setmetatable({}, {__index = _G})
  local chunk = load(base:sub(1, cut - 1) .. slot .. "\n" .. base:sub(cut), "=schema_lua2_runtime", "t", env)
  if not chunk then fail() end
  local ok, M = pcall(chunk)
  if not ok or type(M) ~= "table" then fail() end
  if type(M.putRanged) ~= "function" or type(M.getRanged) ~= "function" then fail() end
  return M
end

-- One packet of ranged fields through the assembled module: M.getRanged per
-- field over M.BitReader, then the packet end; or M.putRanged per field over
-- M.BitWriter. Only the runtime's own refusal classes are refusals.
local function packet(req)
  local fields = parse_ranges(req.params.ranges)
  if not fields or req.input.__n ~= 1 then fail() end
  local M = assembled(arg[1])
  if req.op == "decode" then
    if type(req.input.bytes) ~= "string" then fail() end
    local bytes = unhex(req.input.bytes)
    if not bytes then fail() end
    local values, bits = {}, nil
    local ok, err = pcall(function()
      local r = M.BitReader.new(bytes, #bytes)
      for i, f in ipairs(fields) do
        local v = M.getRanged(r, f[1], f[2])
        if math.type(v) ~= "integer" then error("not an integer") end
        values[i] = string.format("%d", v)
      end
      bits = r.bits_read
      r:finish()
    end)
    if not ok then
      if type(err) == "table" and err.class == M.Refused then
        say('{"ok":false,"reason":"wire"}\n')
        return
      end
      fail()
    end
    if math.type(bits) ~= "integer" then fail() end
    say(string.format('{"ok":true,"value":{"integers":"%s","bits":%d}}\n', table.concat(values, ","), bits))
    return
  end
  if req.op == "encode" then
    local values = parse_list(req.input.integers)
    if not values or #values ~= #fields then fail() end
    local out, bits
    local ok, err = pcall(function()
      local w = M.BitWriter.new()
      for i, f in ipairs(fields) do
        M.putRanged(w, f[1], f[2], values[i])
      end
      bits = w.bits_written
      w:flush()
      out = w:bytes()
    end)
    if not ok then
      if type(err) == "table" and err.class == M.InvalidValue then
        say('{"ok":false,"reason":"range"}\n')
        return
      end
      fail()
    end
    if type(out) ~= "string" or math.type(bits) ~= "integer" then fail() end
    say(string.format('{"ok":true,"value":{"bytes":"%s","bits":%d}}\n',
      (out:gsub(".", function(c) return string.format("%02x", c:byte()) end)), bits))
    return
  end
  fail()
end

local function main()
  if #arg ~= 1 then fail() end
  local env = setmetatable({}, {__index = _G})
  local chunk = loadfile(arg[1], "t", env)
  if not chunk then fail() end
  if not pcall(chunk) then fail() end
  if type(env.encode) ~= "function" or type(env.decode) ~= "function" then fail() end
  local raw = io.read("*a")
  if type(raw) ~= "string" or #raw == 0 or raw:sub(-1) ~= "\n" then fail() end
  if raw:find("\n", 1, true) ~= #raw then fail() end
  local body = raw:sub(1, -2)
  local req, pos = parse_value(body, 1)
  if pos == nil then fail() end
  pos = skip(body, pos)
  if pos ~= #body + 1 then fail() end
  if not keycount(req, 5) or req.v ~= 1 or req.slot ~= "p03-ranged-int" then fail() end
  if type(req.op) ~= "string" or type(req.params) ~= "table" or type(req.input) ~= "table" then fail() end
  if keycount(req.params, 1) and type(req.params.ranges) == "string" then
    packet(req)
    return
  end
  if not keycount(req.params, 2) then fail() end
  if type(req.params.min) ~= "string" or type(req.params.max) ~= "string" then fail() end
  local lo = parse_i64(req.params.min)
  local hi = parse_i64(req.params.max)
  if lo == nil or hi == nil then fail() end
  if req.op == "decode" then
    if req.input.__n ~= 1 or type(req.input.bytes) ~= "string" then fail() end
    local bytes = unhex(req.input.bytes)
    if not bytes then
      say('{"ok":false,"reason":"wire"}\n')
      return
    end
    local ok, kind, a, b = pcall(env.decode, lo, hi, bytes)
    if not ok then fail() end
    if kind == "wire" then
      say('{"ok":false,"reason":"wire"}\n')
      return
    end
    if kind ~= "ok" or math.type(a) ~= "integer" or math.type(b) ~= "integer" then fail() end
    say(string.format('{"ok":true,"value":{"integer":"%d","bits":%d}}\n', a, b))
    return
  end
  if req.op == "encode" then
    if req.input.__n ~= 1 or type(req.input.integer) ~= "string" then fail() end
    local value = parse_i64(req.input.integer)
    if value == nil then
      say('{"ok":false,"reason":"range"}\n')
      return
    end
    local ok, kind, a, b = pcall(env.encode, lo, hi, value)
    if not ok then fail() end
    if kind == "range" then
      say('{"ok":false,"reason":"range"}\n')
      return
    end
    if kind ~= "ok" or type(a) ~= "string" or math.type(b) ~= "integer" then fail() end
    say(string.format('{"ok":true,"value":{"bytes":"%s","bits":%d}}\n', a, b))
    return
  end
  fail()
end

main()
