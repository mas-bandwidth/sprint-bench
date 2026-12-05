-- Exercise each export in a separate process. Both receive the native contract.
local args = {table.unpack(arg, 2)}
if io.read("*a") ~= table.concat(args, " ") .. "\n" then os.exit(1) end
local call
local env = setmetatable({}, {__index = _G})
if args[1] == "@module" then
    table.remove(args, 1)
    local module = assert(loadfile("foundation.lua", "t", env))()
    call = module.slot_t01_table_scalars
else
    assert(loadfile(arg[1], "t", env))()
    call = rawget(env, "run")
end
local reply = assert(call)(args)
if type(reply) ~= "string" or reply:find("[\r\n\128-\255]") then os.exit(1) end
io.write(reply, "\n")
