; Direct page, bank 0
px = 0
py = 1
score = 3
screen = 4
tick = 5
; BG1 map addresses in $400-word units, already shifted for BG1SC
TITLE = $14
PLAY = $18
PAUSE = $1c
WIN = $20
LOSS = $24

.include "runtime.inc"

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
audio_driver
.include "sound.inc"
sequencer STEP_FRAMES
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
