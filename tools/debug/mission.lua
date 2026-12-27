-- Mission window and popup viewer for tools/qa_battle.py: a second --script after warp.lua.
--   MISSIONFILE  records of 8 x 40 bytes (NUL padded): field, objective, 4 enemy lines, 2 guests. Needs the mission card
--                on screen (SCENE='s_e' and the keys to it): every frame draws it again, so each record gets a few.
--   POPUPFILE    records of 1 + 87 bytes: "1" for a Yes/No question or "0", then the text. Needs WKEYS that keep opening
--                and closing the "Finish changing equipment?" box: each opening gets the next text.
--   CARDFILE     records of 2 x 40 bytes: two rows. Needs CONTINUE pressed again and again with an empty card: "The Memory
--                Card" and "has no save data." become the next record's rows.
--   TAGFILE      records of 16 bytes: an element tag such as "[Fire]". Needs a unit's weapon list, which draws "[None]".
-- Shots: mission_0001.png..., popup_0001.png..., card_0001.png... or tag_0001.png... in record order.
local mem = PCSX.getMemPtr()
local FREE = 0x600000             -- debug-only RAM above 2 MB (the emulator's 8Megs setting)
local function u32(a)
  a = a % 0x800000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local function poke32(a, v)
  a = a % 0x800000
  for i = 0, 3 do mem[a + i] = math.floor(v / 256 ^ i) % 256 end
end
local function read(path)
  local f = assert(io.open(path, "rb"))
  local data = f:read("*a")
  f:close()
  for i = 1, #data do mem[FREE + i - 1] = data:byte(i) end
  return #data
end

if MISSIONFILE then
  local FIELD, REC, HOLD = 40, 320, 6
  local size, count, at, since
  L.on_exec(0x80046040, function()        -- draw(.., x, y, text)
    if u32(0x80046040) ~= 0x27bdffc8 then return end
    local r = PCSX.getRegisters().GPR.n
    local ra, y, n = tonumber(r.ra) % 0x200000, tonumber(r.a3), nil
    if ra == 0x30394 then n = 0 elseif ra == 0x303b8 then n = 1
    elseif ra == 0x303d8 then n = 2 + (y - 82) / 16
    elseif ra == 0x30414 then n = 6 + (y - 82) / 16 else return end
    if not count then
      size = read(MISSIONFILE)
      count, at, since = size / REC, 1, L.frame + 60
    end
    poke32(tonumber(r.sp) + 16, 0x80000000 + FREE + (at - 1) * REC + n * FIELD)
  end)
  L.on_frame(function(n)
    if not count or n < since + HOLD then return end
    L.shot(string.format("mission_%04d.png", at))
    L.log("MISSION " .. at)
    if at >= count then L.stop(); return end
    at, since = at + 1, n
    for i = 0, 441 * 2 - 1 do mem[0xb5f38 + i] = 0 end   -- the letter cache, as in panel.lua
  end)
end

if TAGFILE then
  local REC, HOLD = 16, 20                -- one element tag each
  local count, at, since
  L.on_exec(0x80046040, function()
    if u32(0x80046040) ~= 0x27bdffc8 then return end
    local slot = tonumber(PCSX.getRegisters().GPR.n.sp) + 16
    if mem[u32(slot) % 0x800000] ~= 0xdb then return end      -- "[" of the tag
    if not count then count, at, since = read(TAGFILE) / REC, 1, L.frame end
    poke32(slot, 0x80000000 + FREE + (at - 1) * REC)
  end)
  L.on_frame(function(n)
    if not count or n < since + HOLD then return end
    L.shot(string.format("tag_%04d.png", at))
    L.log("TAG " .. at)
    if at >= count then L.stop(); return end
    at, since = at + 1, n
  end)
end

if CARDFILE then
  local REC = 80                          -- two rows of 40
  local function is(address, text)
    for i = 1, #text do if mem[(address + i - 1) % 0x800000] ~= text:byte(i) + 128 then return false end end
    return mem[(address + #text) % 0x800000] == 0
  end
  local count, at, shootAt = nil, 0, nil
  L.on_exec(0x80025460, function()        -- row(text) of a MCARD message
    if u32(0x80025460) ~= 0x27bdffd8 then return end
    local r = PCSX.getRegisters().GPR.n
    local text = tonumber(r.a0)
    if not count then count = read(CARDFILE) / REC end
    if is(text, "The Memory Card ") and not shootAt and at < count then
      at = at + 1
      r.a0, shootAt = 0x80000000 + FREE + (at - 1) * REC, L.frame + 60
    elseif is(text, "has no save data. ") and shootAt then
      r.a0 = 0x80000000 + FREE + (at - 1) * REC + 40
    end
  end)
  L.on_frame(function(n)
    if not shootAt or n < shootAt then return end
    shootAt = nil
    L.shot(string.format("card_%04d.png", at))
    L.log("CARD " .. at)
    if at >= count then L.stop() end
  end)
end

if POPUPFILE then
  local REC = 88
  local count, at, shootAt = nil, 0, nil
  L.on_exec(0x8003b36c, function()        -- popup(text, yes/no)
    if u32(0x8003b36c) ~= 0x27bdffe0 then return end
    if not count then count = read(POPUPFILE) / REC end
    if at >= count then return end
    local r = PCSX.getRegisters().GPR.n
    r.a0, r.a1 = 0x80000000 + FREE + at * REC + 1, mem[FREE + at * REC] - 48
    at, shootAt = at + 1, L.frame + 40
  end)
  L.on_frame(function(n)
    if not shootAt or n < shootAt then return end
    shootAt = nil
    L.shot(string.format("popup_%04d.png", at))
    L.log("POPUP " .. at)
    if at >= count then L.stop() end
  end)
end
