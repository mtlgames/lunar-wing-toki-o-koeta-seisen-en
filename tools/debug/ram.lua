-- Third --script on an English build: the code, fonts and moved strings the build adds after SLPM
-- (8001C000-8001CE00 and 8001D000-8001E800) must stay as the disc loads them. 8001CE00 is scratch.
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local RANGES = {{0x1c000, 0x0e00}, {0x1d000, 0x1800}}
local first, dirty
local function snapshot()
  local parts = {}
  for _, r in ipairs(RANGES) do parts[#parts + 1] = ffi.string(mem + r[1], r[2]) end
  return table.concat(parts)
end
L.on_frame(function(n)
  if n % 20 ~= 0 or dirty then return end
  local now = snapshot()
  -- Taken once the hooks and the strings are in: the game's own programs run only after that.
  if not first then
    if mem[0x1c000] ~= 0 then
      first = now
      L.log("RAM_KEPT watching from frame " .. n)
    end
    return
  end
  if now ~= first then
    dirty = true
    L.log("RAM_CHANGED at frame " .. n)
  end
end)
