-- p03-ranged-int protocol. The slot module supplies encode/decode.
-- A missing pair exits 1 with no record. error("stop", 0) halts before stdout.
local function die()
	error("transport", 0)
end

local function hexv(c)
	if c >= 48 and c <= 57 then
		return c - 48
	end
	if c >= 97 and c <= 102 then
		return c - 87
	end
	if c >= 65 and c <= 70 then
		return c - 55
	end
	return nil
end

local function unhex(s)
	if #s % 2 ~= 0 then
		return nil
	end
	local out = {}
	local n = 0
	for i = 1, #s, 2 do
		local a = hexv(string.byte(s, i))
		local b = hexv(string.byte(s, i + 1))
		if not a or not b then
			return nil
		end
		n = n + 1
		out[n] = string.char(a * 16 + b)
	end
	return table.concat(out)
end

local P = { s = "", i = 1 }

local function peek()
	return string.byte(P.s, P.i) or -1
end

local function skip()
	while true do
		local c = peek()
		if c == 32 or c == 9 or c == 10 or c == 13 then
			P.i = P.i + 1
		else
			break
		end
	end
end

local function eat(ch)
	skip()
	if peek() ~= ch then
		die()
	end
	P.i = P.i + 1
end

local function parse_string()
	eat(34)
	local parts = {}
	local n = 0
	while true do
		local c = peek()
		if c < 0 then
			die()
		end
		P.i = P.i + 1
		if c == 34 then
			return table.concat(parts)
		end
		if c == 92 then
			local e = peek()
			if e < 0 then
				die()
			end
			P.i = P.i + 1
			if e == 34 or e == 92 or e == 47 then
				c = e
			elseif e == 98 then
				c = 8
			elseif e == 102 then
				c = 12
			elseif e == 110 then
				c = 10
			elseif e == 114 then
				c = 13
			elseif e == 116 then
				c = 9
			elseif e == 117 then
				local code = 0
				for _ = 1, 4 do
					local h = hexv(peek())
					if not h then
						die()
					end
					P.i = P.i + 1
					code = code * 16 + h
				end
				if code >= 128 then
					die()
				end
				c = code
			else
				die()
			end
		elseif c < 32 then
			die()
		end
		n = n + 1
		parts[n] = string.char(c)
	end
end

local function parse_number()
	skip()
	if peek() ~= 49 then
		die()
	end
	P.i = P.i + 1
	local n = peek()
	if (n >= 48 and n <= 57) or n == 46 or n == 101 or n == 69 or n == 43 or n == 45 then
		die()
	end
	return 1
end

local function parse_object()
	eat(123)
	skip()
	local obj = {}
	local seen = {}
	if peek() == 125 then
		P.i = P.i + 1
		return obj
	end
	while true do
		local key = parse_string()
		if seen[key] then
			die()
		end
		seen[key] = true
		eat(58)
		skip()
		local c = peek()
		local value
		if c == 34 then
			value = parse_string()
		elseif c == 123 then
			value = parse_object()
		elseif c == 49 then
			value = parse_number()
		else
			die()
		end
		obj[key] = value
		skip()
		c = peek()
		if c == 125 then
			P.i = P.i + 1
			return obj
		end
		if c ~= 44 then
			die()
		end
		P.i = P.i + 1
	end
end

local function keys(obj, ...) 
	local want = { ... }
	local n = 0
	for _ in pairs(obj) do
		n = n + 1
	end
	if n ~= #want then
		return false
	end
	for i = 1, #want do
		if obj[want[i]] == nil then
			return false
		end
	end
	return true
end

local function say(line)
	print(line)
end

local function halt_or_die(ok, err)
	if ok then
		return
	end
	if err == "stop" then
		return true
	end
	die()
end

local function finish_encode(ok, a, b)
	if halt_or_die(ok, a) then
		return
	end
	if a == "range" and b == nil then
		say('{"ok":false,"reason":"range"}')
		return
	end
	if type(a) ~= "string" or type(b) ~= "number" or b ~= math.floor(b) or b < 0 or b > 64 then
		die()
	end
	if #a % 2 ~= 0 or not unhex(a) then
		die()
	end
	for i = 1, #a do
		local c = string.byte(a, i)
		if not ((c >= 48 and c <= 57) or (c >= 97 and c <= 102)) then
			die()
		end
	end
	say(string.format('{"ok":true,"value":{"bytes":"%s","bits":%d}}', a, b))
end

local function finish_decode(ok, a, b)
	if halt_or_die(ok, a) then
		return
	end
	if a == "wire" and b == nil then
		say('{"ok":false,"reason":"wire"}')
		return
	end
	if type(a) ~= "string" or type(b) ~= "number" or b ~= math.floor(b) or b < 0 or b > 64 then
		die()
	end
	if a == "-0" or string.match(a, "^-?%d+$") ~= a then
		die()
	end
	if #a > 1 and string.byte(a, 1) == 48 then
		die()
	end
	if #a > 2 and string.byte(a, 1) == 45 and string.byte(a, 2) == 48 then
		die()
	end
	say(string.format('{"ok":true,"value":{"integer":"%s","bits":%d}}', a, b))
end

if select("#", ...) ~= 1 then
	die()
end
local hexarg = ...
if type(hexarg) ~= "string" or #hexarg == 0 or #hexarg % 2 ~= 0 then
	die()
end
local rawin = unhex(hexarg)
if not rawin then
	die()
end
if string.byte(rawin, #rawin) ~= 10 then
	die()
end
for i = 1, #rawin - 1 do
	if string.byte(rawin, i) == 10 then
		die()
	end
end
P.s = string.sub(rawin, 1, #rawin - 1)
P.i = 1
if P.s == "" then
	die()
end
local req = parse_object()
skip()
if P.i <= #P.s then
	die()
end
if not keys(req, "v", "slot", "op", "params", "input") then
	die()
end
if req.v ~= 1 or req.slot ~= "p03-ranged-int" or type(req.op) ~= "string" then
	die()
end
if type(req.params) ~= "table" or type(req.input) ~= "table" then
	die()
end
if not keys(req.params, "min", "max") then
	die()
end
if type(req.params.min) ~= "string" or type(req.params.max) ~= "string" then
	die()
end

local loaded, mod = pcall(require, "./slot_p03-ranged-int")
if not loaded or type(mod) ~= "table" or type(mod.encode) ~= "function" or type(mod.decode) ~= "function" then
	die()
end

local lo, hi = req.params.min, req.params.max
if req.op == "decode" then
	if not keys(req.input, "bytes") or type(req.input.bytes) ~= "string" then
		die()
	end
	local raw = unhex(req.input.bytes)
	if not raw then
		say('{"ok":false,"reason":"wire"}')
		return
	end
	finish_decode(pcall(mod.decode, lo, hi, raw))
	return
end
if req.op == "encode" then
	if not keys(req.input, "integer") or type(req.input.integer) ~= "string" then
		die()
	end
	finish_encode(pcall(mod.encode, lo, hi, req.input.integer))
	return
end
die()
