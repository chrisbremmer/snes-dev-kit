; Palette entries 1 through 13 are the only changing parts of the panel.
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
    stz $212d
    stz $212e
    stz $212f
    stz $2130
    stz $2131
    stz $2133
    lda #1
    sta $2105
    sta $212c
    stz $2106
    lda #$20
    sta $2107
    stz $210b
    stz $210d
    stz $210d
    lda #$ff
    sta $210e
    sta $210e
    lda #$80
    sta $2115
    ldx #0
    stx $2116
@tiles:
    lda tiles,x
    sta $2118
    inx
    lda tiles,x
    sta $2119
    inx
    cpx #tilemap-tiles
    bne @tiles
    ldx #$2000
    stx $2116
    ldx #0
@map:
    lda tilemap,x
    sta $2118
    inx
    lda tilemap,x
    sta $2119
    inx
    cpx #2048
    bne @map
    stz $2121
    lda #$62
    sta $2122
    lda #$20
    sta $2122
    lda #14
    sta $2121
    lda #$ff
    sta $2122
    lda #$7f
    sta $2122
    lda #$f8
    sta $2122
    lda #$26
    sta $2122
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
    lda #1
    sta $2121
    ldx #0
@lamp:
    rep #$20
    lda $4218
    and masks,x
    cpx #24
    beq @neutral
    cmp #0
    bne @on
    bra @off
@neutral:
    cmp #0
    beq @on
@off:
    lda #$1ce7
    bra @write
@on:
    lda #$7fe0
@write:
    sep #$20
    sta $2122
    xba
    sta $2122
    inx
    inx
    cpx #26
    bne @lamp
    lda #15
    sta $2100
    bra frame

trap:
    jmp reset
masks:
    .word $0800,$0400,$0200,$0100 ; Up Down Left Right
    .word $8000,$4000,$0080,$0040 ; B Y A X
    .word $0020,$0010,$2000,$1000 ; L R Select Start
    .word $fff0                    ; neutral if all released
tiles:
    .incbin "tiles.bin"
tilemap:
    .incbin "map.bin"
.segment "HEADER"
.byte "PAD PANEL            "
.byte $20,0,5,0,1,0,0
.word $ffff,0
.repeat 14
    .addr trap
.endrepeat
.addr reset,trap
