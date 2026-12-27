-- Optional second --script after warp.lua: hold the purse at MONEY, for the widest number the shop can show.
local mem = PCSX.getMemPtr()
L.on_frame(function()
  for i = 0, 3 do mem[0x10400 + 0x198 + i] = math.floor(MONEY / 256 ^ i) % 256 end
end)
