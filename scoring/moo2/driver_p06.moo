-- p06-strings-bytes line driver (tools/line_bridge.py protocol). The tokens arrive
-- as script arguments (moo driver.moo -a TOKENS...). The slot module
-- slot_p06-strings-bytes.moo supplies decode/encode; this file only parses tokens
-- and formats the one reply line. Any transport fault raises, so moo exits
-- nonzero and the case fails.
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
	return nil
end

local function unhex(tok)
	if tok == "-" then
		return ""
	end
	if #tok == 0 or #tok % 2 ~= 0 then
		die()
	end
	local out = {}
	for i = 1, #tok, 2 do
		local a = hexv(string.byte(tok, i))
		local b = hexv(string.byte(tok, i + 1))
		if not a or not b then
			die()
		end
		out[#out + 1] = string.char(a * 16 + b)
	end
	return table.concat(out)
end

local function tohex(s)
	if s == "" then
		return "-"
	end
	local out = {}
	for i = 1, #s do
		out[i] = string.format("%02x", string.byte(s, i))
	end
	return table.concat(out)
end

local function is_dec(s)
	return type(s) == "string" and (s == "0" or string.match(s, "^[1-9]%d*$") ~= nil)
end

local REASONS = {
	decode = {
		past_end = true, trailing_data = true, nonzero_padding = true,
		value_out_of_range = true, embedded_nul = true, invalid_utf8 = true,
	},
	encode = { invalid_value = true, embedded_nul = true, invalid_utf8 = true },
}

local nargs = select("#", ...)
if nargs ~= 4 then
	die()
end
local op, layout, maxtok, data = ...
if (op ~= "decode" and op ~= "encode") or (layout ~= "string" and layout ~= "bytes") then
	die()
end
if not is_dec(maxtok) or #maxtok > 10 then
	die()
end
local max = tonumber(maxtok)
if max > 2147483647 then
	die()
end
local raw = unhex(data)

local loaded, mod = pcall(require, "./slot_p06-strings-bytes")
if not loaded or type(mod) ~= "table" or type(mod.encode) ~= "function" or type(mod.decode) ~= "function" then
	die()
end

local ok, a, b = pcall(mod[op], layout, max, raw)
if not ok then
	die()
end
if type(a) == "string" and b == nil and REASONS[op][a] then
	print("refuse " .. a)
	return
end
if type(a) ~= "string" or type(b) ~= "number" or b ~= math.floor(b) or b < 0 then
	die()
end
if op == "encode" and #a ~= (b + 7) // 8 then
	die()
end
print(string.format("ok %d %s", b, tohex(a)))
