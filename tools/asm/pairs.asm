.psx
.create "work/disc/pairs.bin", 0x8001c000
; ASCII with bit 7 set on both bytes. Keep the BIOS path for non-pairs
; (including the CRLF probe, built-in digits and spaces).
    ori t0, zero, 0xa0a0
    sltu t0, a0, t0
    beqz t0, large
    nop
    j 0x8002a044
    nop
.org 0x8001c020
    ori t0, zero, 0xa0a0
    sltu t0, a0, t0
    beqz t0, large
    nop
    j 0x80028854
    nop
.org 0x8001c040
; Battle's 12x12 lookup receives a little-endian pair, returns
; eleven halfwords (bit 0 leftmost). The renderer adds the shadow.
    andi t0, a0, 255
    sltiu t1, t0, 0xa0
    beqz t1, small
    srl t1, a0, 8
    j 0x8004572c
    nop
small:
    sll t0, t0, 4
    sll t1, t1, 4
    li t2, 0x8001c800 - 0xa00
    addu t0, t0, t2
    addu t1, t1, t2
    li v0, 0x8001ce00
    move t2, v0
    addiu t3, v0, 22
tinyrow:
    lbu t4, 0(t0)
    lbu t5, 0(t1)
    addiu t0, t0, 1
    sll t5, t5, 6
    or t4, t4, t5
    sh t4, 0(t2)
    addiu t2, t2, 2
    bne t2, t3, tinyrow
    addiu t1, t1, 1
    jr ra
    nop
large:
    srl t0, a0, 8
    andi t1, a0, 255
    sll t0, t0, 4
    sll t1, t1, 4
    li t2, 0x8001c200 - 0xa00
    addu t0, t0, t2
    addu t1, t1, t2
    li v0, 0x8001ce00
    move t2, v0
    addiu t3, v0, 30
bigrow:
    lbu t4, 0(t0)
    lbu t5, 0(t1)
    addiu t0, t0, 1
    sb t4, 0(t2)
    sb t5, 1(t2)
    addiu t2, t2, 2
    bne t2, t3, bigrow
    addiu t1, t1, 1
    jr ra
    nop
.close
