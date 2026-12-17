.setcpu "65816"
.smart
; Direct page, bank 0
px = 0
py = 1
score = 3
screen = 4
tick = 5
held = 7
pressed = 8
beat = 9
note = 10
; BG1 map addresses in $400-word units, already shifted for BG1SC
TITLE = $14
PLAY = $18
PAUSE = $1c
WIN = $20
LOSS = $24

.macro transfer reg, source, length, mode
    lda #mode
    sta $4300
    lda #reg
    sta $4301
    ldx #source
    stx $4302
    stz $4304
    ldx #length
    stx $4305
    lda #1
    sta $420b
.endmacro

.macro vram address, source, length
    ldx #address
    stx $2116
    transfer $18, source, length, 1
.endmacro

.segment "CODE"
reset:
    sei
    clc
    xce
    cld
    rep #$38
    ldx #$1fff
    txs
    lda #0
    tcd
    sep #$20
    lda #$80
    sta $2100
    stz $4200
    stz $420c
    stz $420b
    stz $2106
    stz $210b
    stz $212d
    stz $212e
    stz $212f
    stz $2130
    stz $2131
    stz $2133
    ldx #$0d
@offsets:
    stz $2100,x
    stz $2100,x
    inx
    cpx #$11
    bne @offsets
    lda #1
    sta $2105
    lda #2
    sta $2101
    lda #$10
    sta $2108
    lda #$13
    sta $212c
    lda #$80
    sta $2115
    vram 0, background, maps-background
    vram $1000, maps, objects-maps
    vram $4000, objects, endobj-objects
    stz $2121
    transfer $22, palette, 32, 0
    lda #128
    sta $2121
    transfer $22, palette, 32, 0

    ; Hide unused sprites, set large size bits for the first two.
    stz $2102
    stz $2103
    ldx #128
    lda #240
@hide:
    stz $2104
    sta $2104
    stz $2104
    stz $2104
    dex
    bne @hide
    lda #10
    sta $2104
    ldx #31
@small:
    stz $2104
    dex
    bne @small
    jsr upload
    lda #1
    sta $4200
    stz held
    jsr init
frame:
    bit $4212
    bmi frame
@wait:
    bit $4212
    bpl @wait
    ; Allow auto-joypad read to begin before polling busy.
    ldx #100
@delay:
    dex
    bne @delay
@busy:
    lda $4212
    and #1
    bne @busy
    lda held
    eor #$ff
    and $4219
    sta pressed
    lda $4219
    sta held
    stz $2140
    jsr update
    jsr draw
    lda #15
    sta $2100
    bra frame

init:
    lda #TITLE
    sta screen
    lda #120
    sta px
    lda #12
    sta py
    stz score
    stz tick
    stz beat
    stz note
    rts

update:
    lda pressed
    and #$20
    bne init
    lda screen
    cmp #WIN
    bcs @done
    lda pressed
    and #$10
    beq @check
    lda screen
    cmp #PLAY
    beq @pause
    lda #PLAY
    sta screen
    rts
@pause:
    lda #PAUSE
    sta screen
@done:
    rts
@check:
    lda screen
    cmp #PAUSE
    beq @done
    jsr song
    inc tick
    lda screen
    cmp #PLAY
    bne @done
    lda held
    and #1
    beq @left
    lda px
    cmp #240
    bcs @fall
    inc px
    inc px
    bra @fall
@left:
    lda held
    and #2
    beq @fall
    lda px
    beq @fall
    dec px
    dec px
@fall:
    inc py
    inc py
    lda py
    cmp #172
    bcc @done
    ; Catch within twelve pixels of the cargo center.
    lda score
    tax
    lda px
    sec
    sbc targetX,x
    clc
    adc #12
    cmp #25
    bcs @loss
    lda score
    asl
    tay
    ldx chime,y
    stx $2141
    lda #1
    sta $2140
    stz beat
    lda #12
    sta py
    inc score
    lda score
    cmp #3
    bne @done
    lda #WIN
    sta screen
    rts
@loss:
    ldx #190
    stx $2141
    lda #1
    sta $2140
    lda #LOSS
    sta screen
    rts

draw:
    lda screen
    sta $2107
    stz $2102
    stz $2103
    lda px
    sta $2104
    lda #184
    sta $2104
    lda tick
    lsr
    lsr
    and #2
    sta $2104
    lda #$30
    sta $2104
    lda score
    tax
    lda targetX,x
    sta $2104
    lda screen
    cmp #PLAY
    beq @cargo
    lda #240
    bra @write
@cargo:
    lda py
@write:
    sta $2104
    lda tick
    lsr
    lsr
    lsr
    and #2
    ora #4
    sta $2104
    lda #$30
    sta $2104
    stz $2102
    stz $2103
    rts
targetX: .byte 184,56,152,0
trap: jmp reset
.include "sound.inc"
palette: .incbin "pal"
background: .incbin "bg"
maps:
    .incbin "space"
    .incbin "title"
    .incbin "play"
    .incbin "pause"
    .incbin "win"
    .incbin "loss"
objects: .incbin "obj"
endobj:

.segment "HEADER"
.byte "ORBIT DROP           "
.byte $20,0,5,0,1,0,0
.word $ffff,0
.repeat 14
    .addr trap
.endrepeat
.addr reset,trap
