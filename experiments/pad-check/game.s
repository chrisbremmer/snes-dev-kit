; Pad Check. Encode controller 1 as a single 12-bit color in CGRAM 0.
.setcpu "65816"
.smart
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
    lda #1
    sta $4200               ; automatic joypad reads
frame:
    bit $4212
    bmi frame
@wait:
    bit $4212
    bpl @wait
    ldx #100                ; allow the auto-read to begin
@delay:
    dex
    bne @delay
@busy:
    lda $4212
    and #1
    bne @busy
    stz $2121
    rep #$20
    lda $4218               ; B Y Select Start Up Down Left Right A X L R ----
    lsr a
    lsr a
    lsr a
    lsr a
    sep #$20
    sta $2122               ; write both bytes to the same palette port
    xba
    sta $2122
    lda #15
    sta $2100
    bra frame

trap:
    jmp reset
.segment "HEADER"
.byte "PAD CHECK            "
.byte $20,0,5,0,1,0,0
.word $ffff,0
.repeat 14
    .addr trap
.endrepeat
.addr reset,trap
