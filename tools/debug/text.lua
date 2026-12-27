-- Optional second --script after warp.lua on a marker build.
-- Log distinct print calls, including the dynamic suffixes and their coordinates.
local mem = PCSX.getMemPtr()
local function byte(a) return mem[a % 0x800000] end
local function word(a)
  return byte(a) + 256*byte(a+1) + 65536*byte(a+2) + 16777216*byte(a+3)
end
local seen = {}
if TRACE_PC then
  L.on_frame(function(n)
    if n%50 == 0 then
      local regs = PCSX.getRegisters()
      L.log(string.format("PC %d %08x ra=%08x sp=%08x",n,regs.pc,regs.GPR.n.ra,regs.GPR.n.sp))
    end
  end)
end
local function trace(kind, caller, x, y, addr, length)
  local s = ""
  for i=0,length-1 do
    local b = byte(addr+i)
    if b == 0 then break end
    if b >= 160 and b <= 254 then s = s .. string.char(b-128)
    elseif b >= 32 and b < 127 then s = s .. string.char(b)
    elseif b == 10 then s = s .. "|"
    else s = s .. string.format("<%02x>",b) end
  end
  local key = string.format("%s %05x %d,%d %08x %s",kind,caller%0x200000,x,y,addr,s)
  if not seen[key] then
    seen[key] = true
    L.log("DRAW " .. L.frame .. " " .. key)
  end
end
L.on_exec(0x80046040,function()
  if word(0x80046040) ~= 0x27bdffc8 then return end
  local r = PCSX.getRegisters().GPR.n
  -- Test the actual drawing area independently of short in-place literals.
  -- Each draw consumes the pointer immediately, before the next print.
  if STRESS then
    local p, s = word(r.sp+16), nil
    if r.ra == 0x80030394 or r.ra == 0x800303b8 then
      s = "[FIELD] The quick brown fox jump"
      if r.ra == 0x800303b8 then s = "[QUEST] The quick brown fox jump" end
    elseif r.a2 == 8 and r.a3 == 8 and SCENE ~= "shop" then s = "[UNIT] Quick fox"
    elseif r.a2 == 36 and r.a3 == 19 then s = "[ITEM] Quick fox"
    elseif r.a2 == 112 and r.a3 == 14 then s = "[GEAR] Quick fox"
    end
    if s then
      for i=1,#s do mem[0x610000+i-1]=s:byte(i)+128 end
      mem[0x610000+#s]=0
      for i=0,3 do mem[(r.sp+16+i)%0x800000]=math.floor(0x80610000/256^i)%256 end
    end
  end
  trace("B",r.ra,r.a2,r.a3,word(r.sp+16),100)
end)
L.on_exec(0x8002633c,function()
  if word(0x8002633c) ~= 0x27bdff38 then return end
  local r = PCSX.getRegisters().GPR.n
  trace("V",r.ra,r.a1,r.a2,r.a0,(r.a1*2+2)*r.a2-2)
end)
L.on_exec(0x80022f90,function()
  if word(0x80022fa4) ~= 0x2c420080 then return end
  local r = PCSX.getRegisters().GPR.n
  trace("M",r.ra,byte(r.s2),byte(r.s2+2),r.s1,96)
end)
