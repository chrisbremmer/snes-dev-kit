; Direct page, bank 0
px = 0
py = 1
face = 2
score = 3
screen = 4
tick = 5
scroll = 6
; BG1 map addresses in $400-word units, already shifted for BG1SC
TITLE = $14
PLAY = $18
PAUSE = $1c
WIN = $20

.include "runtime.inc"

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
audio_driver
.include "sound.inc"
sequencer STEP_FRAMES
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
