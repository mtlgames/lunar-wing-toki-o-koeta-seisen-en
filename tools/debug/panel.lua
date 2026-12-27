-- Item viewer for tools/qa_battle.py: a second --script after warp.lua with SCENE='shop_list'. The shop draws its panel
-- (name on one line, description on three) every frame from a formatted copy: the copy gets one record after another.
--   PANELFILE   records of 105 bytes: name (17, NUL padded) and description (88, NUL padded), as the disc stores them
-- Shots: panel_0001.png... in record order.
local mem = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x800000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local f = assert(io.open(PANELFILE, "rb"))
local data = f:read("*a")
f:close()
local REC, NAME = 105, 17
local HOLD = HOLDFRAMES or 6           -- frames per record, the shot is on the last
-- The game keeps the last 441 letter pairs it drew and reuses the slots in turn, also one still on screen (docs/re/
-- text.md). Texts this fast would run into that, so each starts with the list empty; KEEPCACHE=true leaves it alone.
local function forget() for i = 0, 441 * 2 - 1 do mem[0xb5f38 + i] = 0 end end
local count = #data / REC
local at, since = 0, nil
local function put(address, from, len)
  for i = 0, len - 1 do mem[(address + i) % 0x800000] = data:byte(from + i + 1) or 0 end
end
L.on_exec(0x80046040, function()          -- draw(.., x, y, text) in BATTLE.EXE
  if u32(0x80046040) ~= 0x27bdffc8 then return end
  local r = PCSX.getRegisters().GPR.n
  if tonumber(r.ra) % 0x200000 ~= 0x464a8 or tonumber(r.a2) ~= 8 then return end
  local y, text = tonumber(r.a3), u32(tonumber(r.sp) + 16)
  if y == 8 then
    if at == 0 then at, since = 1, L.frame + 150 end  -- the panel has just opened: let it settle
    put(text, (at - 1) * REC, NAME)
  elseif y == 24 and at > 0 then
    put(text, (at - 1) * REC + NAME, REC - NAME)
  end
end)
L.on_frame(function(n)
  if at == 0 or n < since + HOLD then return end
  L.shot(string.format("panel_%04d.png", at))
  L.log("PANEL " .. at)
  if at >= count then L.stop(); return end
  at, since = at + 1, n
  if not KEEPCACHE then forget() end
end)
