-- The bridge supplies the same ASCII token line on stdin and in argv.
-- The slot defines the global run(tokens) and returns one ASCII reply string.
local tokens = {table.unpack(arg, 2)}
if io.read("*a") ~= table.concat(tokens, " ") .. "\n" then os.exit(1) end

local slot = setmetatable({}, {__index = _G})
assert(loadfile(arg[1], "t", slot))()
local reply = assert(rawget(slot, "run"))(tokens)
if type(reply) ~= "string" or reply:find("[\r\n\128-\255]") then os.exit(1) end
io.write(reply, "\n")
