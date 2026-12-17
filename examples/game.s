.setcpu "65816"
.smart
; Direct page, bank 0
px = 0
py = 1
face = 2
score = 3
screen = 4
tick = 5
scroll = 6
held = 7
pressed = 8
beat = 9
note = 10
; BG1 map addresses in $400-word units, already shifted for BG1SC
TITLE = $14
PLAY = $18
PAUSE = $1c
WIN = $20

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
    lda #32
    sta px
    lda #112
    sta py
    stz score
    stz face
    stz tick
    stz scroll
    stz beat
    stz note
    rts

update:
    lda pressed
    and #$20
    bne init
    lda screen
    cmp #WIN
    beq @done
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
    lda tick
    and #3
    bne @move
    inc scroll
@move:
    lda screen
    cmp #PLAY
    bne @done
    lda held
    and #1
    beq @left
    stz face
    lda px
    cmp #240
    bcs @left
    inc px
    inc px
@left:
    lda held
    and #2
    beq @up
    lda #$40
    sta face
    lda px
    beq @up
    dec px
    dec px
@up:
    lda held
    and #8
    beq @down
    lda py
    cmp #26
    bcc @down
    dec py
    dec py
@down:
    lda held
    and #4
    beq @collect
    lda py
    cmp #206
    bcs @collect
    inc py
    inc py
@collect:
    ldx #0
    lda score
    tax
    lda px
    sec
    sbc targetX,x
    clc
    adc #10
    cmp #21
    bcs @miss
    lda py
    sec
    sbc targetY,x
    clc
    adc #10
    cmp #21
    bcs @miss
    lda score
    asl
    tay
    ldx chime,y
    stx $2141
    lda #1
    sta $2140
    stz beat
    inc score
    lda score
    cmp #3
    bne @miss
    lda #WIN
    sta screen
@miss:
    rts

draw:
    lda screen
    sta $2107
    lda scroll
    sta $210f
    stz $210f
    stz $2102
    stz $2103
    lda px
    sta $2104
    lda py
    sta $2104
    lda tick
    lsr
    lsr
    and #2
    sta $2104
    lda face
    ora #$30
    sta $2104
    lda score
    tax
    lda targetX,x
    sta $2104
    lda targetY,x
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
targetX: .byte 192,128,64,0
targetY: .byte 112,48,160,240
trap: jmp reset
.include "sound.inc"
palette: .incbin "pal"
background: .incbin "bg"
maps:
    .incbin "sea"
    .incbin "title"
    .incbin "play"
    .incbin "pause"
    .incbin "win"
objects: .incbin "obj"
endobj:

.segment "HEADER"
.byte "REEF RUN             "
.byte $20,0,5,0,1,0,0
.word $ffff,0
.repeat 14
    .addr trap
.endrepeat
.addr reset,trap
