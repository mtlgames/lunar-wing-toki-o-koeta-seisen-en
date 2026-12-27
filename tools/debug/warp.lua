-- Debug warp (phase 2). Reaches any scene from a cold boot without a route or a save.
--   python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/lunar_wing_en.cue --out work/qa/warp \
--       --debugger --script tools/debug/warp.lua --var "SCENE='v_1'" --frames 1500 --sheet
-- SCENE: "v_<id>"    story scene <id> of VISUAL.EXE's table (ids and names: tools/debug/scenes.tsv)
--        "s_<hex>"   step <hex> of SLPM's game-flow table (world map, battle, episode card, story)
--        "shop", "ssmovie0", "ssmovie1", "fntout"   programs no step loads (SPECIAL below)
--        a MENUS name (menus, save/load, in-battle screens, prologue, epilogue)
--        "title"     nothing is skipped: the normal boot
-- How it works (docs/re/disc.md §Game flow): skip TITLE by jumping to the "new game" branch of the main program,
-- write the flow step before the main loop reads it, and for a story scene replace the scene id VISUAL.EXE is
-- about to look up. Each hook checks the instruction first: the programs share one load address.
-- Logs SCENE_OK once the target program is loaded (and, for a story scene, its name was found in SC.ALL).

local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local function u8(a) return mem[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local function poke16(a, v) mem[a % 0x200000] = v % 256; mem[(a + 1) % 0x200000] = math.floor(v / 256) end
local function poke32(a, v) poke16(a, v % 65536); poke16(a + 2, math.floor(v / 65536)) end
local function cstr(a)
  local t = {}
  for i = 0, 63 do
    local c = u8(a + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t)
end

local STATE = 0x80010400       -- the main program's shared state; +0x1ae = flow step
-- Menus and in-battle screens: a warp plus button presses ("FRAMES BUTTONS;..."), counted from the warp.
local function join(...) return table.concat({ ... }, ";") end
local BEGIN = "900 -;8 start;300 -;8 circle;900 -;8 start;300 -;8 circle;1500 -"  -- deploy, then start the battle
local NEWGAME = "1300 -;6 start;500 -;6 start;500 -;6 circle"
local ADVANCE = string.rep("40 -;8 circle;", 40) .. "1 -"
local MENUS = {
  title_menu = { "title", "1300 -;6 start;500 -;6 start" },
  load = { "title", "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle" },
  prologue = { "title", NEWGAME },
  save = { "s_0", "500 -;8 down;100 -;8 down;100 -;8 circle;700 -;8 circle;300 -;8 circle" },
  world_list = { "s_2a", "900 -;8 circle" },
  ship = { "s_2a", "900 -;8 circle;300 -;8 down;100 -;8 circle;300 -;8 circle" },
  shop_list = { "shop", "900 -" .. string.rep(";8 circle;200 -", 9) },
  battle_form = { "s_e", "900 -;8 start;300 -;8 circle" },
  battle_equip = { "s_e", "900 -;8 circle;300 -;8 circle;300 -;8 circle" },
  battle_command = { "s_e", BEGIN },
  battle_orb = { "s_e", join(BEGIN, "8 down;100 -;8 down;100 -;8 circle") },
  battle_item = { "s_e", join(BEGIN, "8 down;100 -;8 down;100 -;8 down;100 -;8 down;100 -;8 circle") },
  epilogue = { "s_ab", ADVANCE },
}
local name = SCENE
if MENUS[SCENE or ""] then
  SCENE, WKEYS = MENUS[name][1], WKEYS or MENUS[name][2]
end

local kind, id = (SCENE or ""):match("^([vs])_(%x+)$")
-- Programs no flow step loads by itself: run step 0 (world map) and swap the program it loads.
-- swap = address of the path string in SLPM; mode = what the map "chose" (high byte of STATE+0x23a, 4 = Mirka's shop).
local SPECIAL = {
  -- Mirka's shop: VISUAL.EXE plays the greeting #SH_01 (scene 379), then BATTLE.EXE draws the shop, then #SH_06.
  shop = { swap = 0x8001105c, mode = 4, scene = 379 },
  ssmovie0 = { swap = 0x800110a4 },
  ssmovie1 = { swap = 0x800110b8 },         -- staff roll
  fntout = { swap = 0x800110cc },           -- leftover flag printer
}
local special = SPECIAL[SCENE or ""]
if kind == "v" then id = tonumber(id) elseif kind == "s" then id = tonumber(id, 16)
elseif special then kind, id = "s", 0
elseif SCENE and SCENE ~= "title" then error("warp.lua: unknown SCENE " .. SCENE) end

-- The step used to get into VISUAL.EXE: step 2 is a plain story step (type 2, no episode card first).
local step = kind == "s" and id or 2
local skipped, stepped, done, swappedProg = false, false, false, false

if kind then
  -- A breakpoint can't change pc under the interpreter, so patch a jump over the two TITLE loads in RAM.
  L.on_exec(0x80011918, function()
    if skipped or u32(0x80011928) ~= 0x3c048001 then return end  -- lui $a0, 0x8001
    skipped = true
    poke32(0x80011928, 0x08004689)   -- j 0x80011a24
    poke32(0x8001192c, 0)            -- nop
    L.log("SKIP_TITLE frame " .. L.frame)
  end)
  L.on_exec(0x80011ac0, function()
    if stepped or u32(0x80011ac0) ~= 0x962401ae then return end  -- lhu $a0, 0x1ae($s1)
    stepped = true
    poke16(STATE + 0x1ae, step)
    -- A battle step stops on the deploy screen: go on to the battle itself (mission card, then the command menu).
    if kind == "s" and not WKEYS and not special and u8(0x80017dac + 2 * step) == 3 then WKEYS = BEGIN end
    L.log(string.format("STEP %x frame %d", step, L.frame))
  end)
end

-- Every program load, so a run shows which program the step started.
L.on_exec(0x80012b1c, function()
  if u32(0x80012b1c) ~= 0x27bdffd8 then return end
  local regs = PCSX.getRegisters().GPR.n
  if stepped and special and not swappedProg then
    swappedProg = true
    regs.a0 = special.swap
    if special.mode then mem[(STATE + 0x23b) % 0x200000] = special.mode end
    if special.scene then poke16(STATE + 0x1bc, special.scene) end
  end
  local path = cstr(tonumber(regs.a0))
  -- BATTLE.EXE's parameter block: +0 = what it shows (0 battle, 1 shop)
  if special and special.mode and path:match("BATTLE") then poke16(0x80010000, 1) end
  L.log("LOAD " .. path .. " frame " .. L.frame)
  if stepped and not done and kind == "s" then
    done = true
    L.log("SCENE_OK " .. SCENE .. " " .. path)
  end
end)

if kind == "v" then
  local swapped = false
  L.on_exec(0x80029548, function()          -- a1 = scene id, about to be searched for in the table at 0x80040A40
    if swapped or u32(0x80029548) ~= 0x00051400 then return end
    swapped = true
    local r = PCSX.getRegisters().GPR.n
    L.log("SCENE_ID " .. tonumber(r.a1) .. " -> " .. id .. " frame " .. L.frame)
    r.a1 = id
  end)
  L.on_exec(0x80029634, function()          -- found: the scene name is copied to 0x8004D790
    if done or not swapped or u32(0x80029634) ~= 0x24040001 then return end
    done = true
    L.log("SCENE_NAME " .. cstr(0x8004D790))
    L.log("SCENE_OK " .. SCENE)
  end)
end

if SCENE == "title" then L.log("SCENE_OK title") end

-- String viewer (tools/debug/view.py): VIEWFILE holds message records (3 rows of 16 glyphs, each row + CRLF =
-- 102 bytes) and VIEWIDS their names. Every 16x3 message the story scene draws takes the next record instead, in
-- the game's own box; each is shot as view_<n>.png and the run stops after the last one.
if VIEWFILE then
  local REC, FREE = 102, 0x600000   -- debug-only RAM above 2 MB (the emulator's 8Megs setting)
  local f = assert(io.open(VIEWFILE, "rb"))
  local data = f:read("*a")
  f:close()
  local names = {}
  for n in (VIEWIDS or ""):gmatch("[^,]+") do names[#names + 1] = n end
  local count, shown, shootAt = #data / REC, 0, nil
  L.on_exec(0x8002633c, function()     -- draw(text, cols, rows, x, y)
    if u32(0x8002633c) ~= 0x27bdff38 or shootAt then return end
    local r = PCSX.getRegisters().GPR.n
    if tonumber(r.a1) ~= 16 or tonumber(r.a2) ~= 3 or shown >= count then return end
    for i = 1, REC do mem[FREE + i - 1] = data:byte(shown * REC + i) end
    r.a0 = 0x80000000 + FREE
    shown = shown + 1
    shootAt = L.frame + 30
    L.log("VIEW " .. (names[shown] or shown) .. " frame " .. L.frame)
  end)
  L.on_frame(function(n)
    if shootAt and n >= shootAt then
      shootAt = nil
      L.shot(string.format("view_%05d.png", shown))
      if shown == count then L.stop() end
    end
  end)
end

-- No SCENE (scene_states.py --sav-cases): nothing is skipped; log when the flag byte has the value the save sets.
if not SCENE and SCENE_FLAG then
  local last
  L.on_frame(function(n)
    local ok = u8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      last = ok
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. "save frame " .. n)
    end
  end)
end

-- Button presses after the warp: WKEYS = "600 -;6 circle;..." ("FRAMES BUTTONS" steps), counted from the frame the
-- target program was reached. Menus and submenus are scenes plus a key list (tools/debug/scenes.tsv).
local queued = false
L.on_frame(function()
  if queued or not WKEYS or not (done or kind == nil) then return end
  queued = true
  for frames, buttons in WKEYS:gmatch("(%d+) ([%w%+%-]+)") do L.press(buttons, tonumber(frames)) end
end)
