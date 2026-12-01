-- The trusted line bridge supplies the individual words as script arguments.
-- Preserve the exact spelling of wide integers, hex and empty fields.
local slot = require("./candidate_slot")
if type(slot) ~= "table" or type(slot.run) ~= "function" then
	error("missing run(tokens)", 0)
end

local function emit(...)
	if select("#", ...) ~= 1 then
		error("expected one reply", 0)
	end
	local reply = ...
	if type(reply) ~= "string" or #reply == 0 then
		error("expected a nonempty reply line", 0)
	end
	for i = 1, #reply do
		local ch = string.byte(reply, i)
		if ch < 32 or ch > 126 then
			error("expected printable ASCII", 0)
		end
	end
	print(reply)
end

emit(slot.run({...}))
