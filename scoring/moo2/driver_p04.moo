-- p04-floats-compressed line driver (tools/line_bridge.py protocol). The tokens arrive
-- as script arguments (moo driver.moo -a TOKENS...). The slot module
-- slot_p04-floats-compressed.moo supplies the four codec functions; this file only parses tokens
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

local function is_lowhex(s, n)
	return type(s) == "string" and #s == n and string.match(s, "^[0-9a-f]+$") ~= nil
end

local function bits_ok(b)
	return type(b) == "number" and b == math.floor(b) and b >= 0
end

local function refusal(a, b, allowed)
	return type(a) == "string" and b == nil and allowed[a] == true
end

local nargs = select("#", ...)
local op, layout = ...
if op ~= "decode" and op ~= "encode" then
	die()
end

local loaded, mod = pcall(require, "./slot_p04-floats-compressed")
if not loaded or type(mod) ~= "table" then
	die()
end
for _, name in ipairs({ "float_decode", "float_encode", "compressed_decode", "compressed_encode" }) do
	if type(mod[name]) ~= "function" then
		die()
	end
end

local function call(f, ...)
	local ok, a, b = pcall(f, ...)
	if not ok then
		die()
	end
	return a, b
end

if layout == "float32" or layout == "float64" then
	if nargs ~= 3 then
		die()
	end
	local width = layout == "float32" and 8 or 16
	local data = select(3, ...)
	if op == "decode" then
		local a, b = call(mod.float_decode, layout, unhex(data))
		if refusal(a, b, { past_end = true, trailing_data = true, nonzero_padding = true, non_finite_float = true }) then
			print("refuse " .. a)
			return
		end
		if b ~= nil or not is_lowhex(a, width) then
			die()
		end
		print("ok " .. a)
		return
	end
	if not is_lowhex(data, width) then
		die()
	end
	local a, b = call(mod.float_encode, layout, data)
	if refusal(a, b, { non_finite_float = true }) then
		print("refuse " .. a)
		return
	end
	if type(a) ~= "string" or not bits_ok(b) or #a ~= (b + 7) // 8 then
		die()
	end
	print(string.format("ok %d %s", b, tohex(a)))
	return
end

if layout == "compressed_float" then
	if nargs ~= 6 then
		die()
	end
	local _, _, mn, mx, res, data = ...
	if op == "decode" then
		local a, b = call(mod.compressed_decode, mn, mx, res, unhex(data))
		if refusal(a, b, { past_end = true, trailing_data = true, nonzero_padding = true, value_out_of_range = true }) then
			print("refuse " .. a)
			return
		end
		if not is_dec(a) or not bits_ok(b) then
			die()
		end
		print(string.format("ok %d %s", b, a))
		return
	end
	if not is_dec(data) then
		die()
	end
	local a, b = call(mod.compressed_encode, mn, mx, res, data)
	if refusal(a, b, { invalid_value = true }) then
		print("refuse " .. a)
		return
	end
	if type(a) ~= "string" or not bits_ok(b) or #a ~= (b + 7) // 8 then
		die()
	end
	print(string.format("ok %d %s", b, tohex(a)))
	return
end
die()
