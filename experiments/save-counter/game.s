; Original battery RAM diagnostic. Use only in isolated emulator fixtures.
.setcpu "65816"
.smart
record = $700000
count = 0
held = 1
.segment "CODE"
reset:
    sei
    clc
    xce
    rep #$38
    ldx #$1fff
    txs
    lda #0
    tcd
    sep #$20
    lda #$80
    sta $2100
    stz $4200
    stz $420b
    stz $420c
    stz $212c
    stz $212d
    stz $2130
    stz $2131
    stz $2133
    stz held
    stz count
    lda f:record
    cmp #$53
    bne invalid
    lda f:record+1
    cmp #1
    bne invalid
    lda f:record+2
    beq invalid
    eor f:record+3
    cmp #$ff
    bne invalid
    lda f:record+2
    sta count
    ldx #$03e0              ; green, valid at boot
    bra begin
invalid:
    ldx #$7c00              ; blue, invalid at boot
begin:
    jsr backdrop
    lda #1
    sta $4200
frame:
    bit $4212
    bmi frame
@wait:
    bit $4212
    bpl @wait
    ldx #100
@delay:
    dex
    bne @delay
@busy:
    lda $4212
    and #1
    bne @busy
    lda $4219
    and #$10                ; controller 1 Start
    beq @released
    cmp held
    beq @show
    sta held
    jsr save
    bra @show
@released:
    stz held
@show:
    lda #15
    sta $2100
    bra frame

save:
    inc count
    bne @nonzero
    inc count
@nonzero:
    lda #0                  ; invalidate before replacing the payload
    sta f:record
    lda #1
    sta f:record+1
    lda count
    sta f:record+2
    eor #$ff
    sta f:record+3
    lda #$53                ; commit marker last
    sta f:record
    lda count
    and #1
    beq @even
    ldx #$001f              ; red, odd count written
    bra backdrop
@even:
    ldx #$03ff              ; yellow, even count written
backdrop:
    stz $2121
    rep #$20
    txa
    sep #$20
    sta $2122
    xba
    sta $2122
    rts

trap:
    jmp reset
.segment "HEADER"
.byte "SAVE COUNTER         "
.byte $20,$02,5,1,1,0,0
.word $ffff,0
.repeat 14
    .addr trap
.endrepeat
.addr reset,trap
