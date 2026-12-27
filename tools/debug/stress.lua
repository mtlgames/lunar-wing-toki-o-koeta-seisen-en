-- Optional second --script after warp.lua: windows at their fullest.
--   MONEY   hold the purse at this, for the widest number the shop can show
--   PARTY   everyone has joined (a warp to the shop or a story scene starts with Resion alone): the shop's lower right
--           panel lists who can use an item, and Nelly's "Love & PB" page lists every girl, each with this value
local mem = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local function poke(at, value, bytes)
  for i = 0, bytes - 1 do mem[at + i] = math.floor(value / 256 ^ i) % 256 end
end
L.on_frame(function()
  if MONEY then poke(0x10598, MONEY, 4) end
end)
if PARTY then
  L.on_exec(0x8003cba4, function()       -- BATTLE.EXE, before the name labels: gp+0x340 = who is in the party
    if u32(0x8003cba8) ~= 0x24516f38 then return end
    poke(tonumber(PCSX.getRegisters().GPR.n.gp) % 0x200000 + 0x340, 0x7f, 2)
  end)
  L.on_exec(0x80026b70, function()       -- VISUAL.EXE, Nelly's list: a table by flow step says who has joined
    if u32(0x80026b74) ~= 0x3c028004 then return end
    poke(0x105ae, 0xa4, 2)
    for i = 0, 6 do poke(0x1059c + 2 * i, PARTY, 2) end
  end)
end
