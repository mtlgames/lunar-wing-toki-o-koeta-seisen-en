-- Story reader for tools/qa_story.py: a second --script after warp.lua. Plays story scenes one after another in one boot,
-- shoots every box the game draws once and presses circle when the shot is taken.
--   JOBS    "<name>:<scene id>:<pick>,...": pick = the option taken at every choice (0 = first; the last one when a
--           choice has fewer). warp.lua's SCENE must be the first job's. Shots go to <name>/m0001.png...
--   WAIT    frames from a draw to its shot
-- Logs "JOB <name>", then "MSG <kind> <hex offset in the scene's SC.ALL block> <shot>": T message, C choice, N speaker,
-- L place, V a string of VISUAL.EXE (affection box, built in RAM), then "STORY_END <name>" when the scene hands over.
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local BLOCK_AT, BLOCK_LEN = 0xa7000, 0x19000
-- The text is drawn off screen, then the box shows it, later still when portraits cross-fade (qa_story.py raises WAIT
-- for a scene whose shots came too early).
local HOLD = WAIT or 32
local AFTER_CHOICE = HOLD + 28  -- the menu closes before the next box shows; the first box waits for the fade in
local RETRY = 12           -- press again when nothing was drawn for so long: a box ignores presses while it opens
local STUCK = 2400         -- frames without a new box before the scene counts as hung
local function u32(a)
  a = a % 0x200000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local jobs, now = {}, 0
for name, id, pick in JOBS:gmatch("([%w_]+):(%d+):(%d+)") do
  jobs[#jobs + 1] = { name = name, id = tonumber(id), pick = tonumber(pick) }
end
local playing = false      -- between a scene's start and the hand-over
local seen, shots, shootAt, pressAt, pending, options, last, lastDraw, afterChoice, over
local asked, again         -- times each choice came up before; the same for the one on screen

local function begin(n)
  seen, shots, shootAt, pressAt, pending, options, last, lastDraw, afterChoice = {}, 0, nil, nil, {}, nil, 0, n, true
  over, asked, again = false, {}, 0
end

local function where(address)
  local a = tonumber(address) % 0x200000
  if a >= BLOCK_AT and a < BLOCK_AT + BLOCK_LEN then return a - BLOCK_AT end
end

-- The main loop reads the flow step: stay on step 2, a plain story scene, whatever the last scene led to.
L.on_exec(0x80011ac0, function()
  if now == 0 or u32(0x80011ac0) ~= 0x962401ae then return end
  mem[0x105ae], mem[0x105af] = 2, 0
end)
L.on_exec(0x80029548, function()         -- a1 = the scene about to be looked up; warp.lua sets the first
  if now == 0 or u32(0x80029548) ~= 0x00051400 or not over then return end
  if jobs[now + 1] then PCSX.getRegisters().GPR.n.a1 = jobs[now + 1].id end
end)
L.on_exec(0x80029634, function()         -- found
  if u32(0x80029634) ~= 0x24040001 then return end
  if playing then over, playing = true, false; return end   -- the scene went on into another by itself
  now = now + 1
  if not jobs[now] then return end
  begin(L.frame)
  playing = true
  L.log("JOB " .. jobs[now].name)
end)
L.on_exec(0x80012b1c, function()         -- a program load after the scene started
  if playing and u32(0x80012b1c) == 0x27bdffd8 then over, playing = true, false end
end)

local function take()      -- shoot and log what was drawn since the last shot
  local fresh = false
  for _, p in ipairs(pending) do
    if p[1] == "V" or not seen[p[2]] then fresh = true end
  end
  local name = "-"
  if fresh then
    shots = shots + 1
    name = string.format("m%04d.png", shots)
    L.shot(jobs[now].name .. "/" .. name)
  end
  for _, p in ipairs(pending) do
    seen[p[2]] = true
    L.log(string.format("MSG %s %x %s", p[1], p[2], name))
  end
  pending = {}
end

L.on_exec(0x8002633c, function()         -- draw(text, cols, rows, x, y)
  if not playing or u32(0x8002633c) ~= 0x27bdff38 then return end
  local r = PCSX.getRegisters().GPR.n
  local cols, rows, ra = tonumber(r.a1), tonumber(r.a2), tonumber(r.ra) % 0x200000
  local at = where(r.a0)
  local kind = "T"
  if ra == 0x269c0 then kind = "N" elseif ra == 0x267f0 then kind = "L" elseif cols == 10 then kind = "C" end
  if not at then
    kind = "V"
    local t = {}
    for i = 0, (cols * 2 + 2) * rows - 3 do t[#t + 1] = string.format("%02x", mem[(tonumber(r.a0) + i) % 0x200000]) end
    L.log(string.format("BYTES %x %s", tonumber(r.a0) % 0x200000, table.concat(t)))
  end
  -- A message without #K gives way to the next by itself: it is on screen until that one shows, so take it now.
  if kind == "T" and pending[1] and pending[#pending][1] == "T" and L.frame - lastDraw > 8 then take() end
  pending[#pending + 1] = { kind, at or tonumber(r.a0) % 0x200000 }
  if kind == "C" then
    options = (options or 0) + rows
    asked[at or 0] = (asked[at or 0] or -1) + 1
    again = asked[at or 0]
  end
  if kind == "T" or kind == "C" or kind == "V" then
    shootAt, pressAt, last = L.frame + (afterChoice and AFTER_CHOICE or HOLD + (kind == "C" and 10 or 0)), nil, L.frame
    lastDraw, afterChoice = L.frame, kind == "C"
  end
end)

local function press(n)
  local moves = 0
  if options then
    moves = math.min(jobs[now].pick + again, options - 1)   -- a menu that comes back gets its next option
    for _ = 1, moves do L.press("down", 6); L.press("-", 14) end
    options = nil
  end
  L.press("circle", 5)
  L.press("-", 3)
  last = n + 20 * moves   -- no second press while the first is still on its way
end

L.on_frame(function(n)
  if now == 0 then return end
  if over then
    if jobs[now] and not jobs[now].closed then
      jobs[now].closed = true
      L.log("STORY_END " .. jobs[now].name .. " frame " .. n)
    end
    if now >= #jobs or n - lastDraw > 2 * STUCK then L.stop() end
    if n % 24 == 0 and L.route_done() then press(n) end  -- through whatever lies before the next scene
    return
  end
  if not playing then return end
  if n - lastDraw > STUCK then L.log("STUCK " .. jobs[now].name); L.stop(); return end
  if shootAt and n >= shootAt then
    shootAt = nil
    take()
    pressAt = n + 2
  elseif pressAt and n >= pressAt then
    pressAt = nil
    press(n)
  elseif not shootAt and not pressAt and last > 0 and n - last > RETRY then
    press(n)
  end
end)
