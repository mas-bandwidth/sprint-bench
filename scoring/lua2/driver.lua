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
  if type(req.op) ~= "string" or not keycount(req.params, 2) or type(req.input) ~= "table" then fail() end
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
