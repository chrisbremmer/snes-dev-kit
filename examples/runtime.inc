; Shared ca65 runtime for the 32 KiB NTSC starters.
; Game owns direct-page bytes 0..6, init/update/draw and asset labels.
.setcpu "65816"
.smart
held = 7
pressed = 8
beat = 9
note = 10

; DMA channel 0, single-bank sources. Reject zero-length transfers
; because the DMA controller interprets zero as a full 64 KiB.
.macro transfer reg, source, length, mode
    .assert length > 0, error, "empty DMA source"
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

; Bank 0 VRAM uploads share the same boundaries in both layouts.
.assert background-palette = 32, error, "expected 16-color palette"
.assert maps-background <= $2000, error, "background tiles overlap maps"
.assert objects-maps <= $6000, error, "maps overlap object tiles"
.assert endobj-objects = 1024, error, "expected 32 object tiles"

; Upload a single block to the standard sound CPU boot ROM.
; Limit all handshakes so a silent APU cannot hang gameplay.
.macro awaitPort
    .local wait,ok
    ldy #0
wait:
    cmp $2140
    beq ok
    dey
    bne wait
    rts
ok:
.endmacro

; SPC700 machine code. $0200 directory, $0204 entry point.
.macro dsp reg, val
    .byte $8f, reg, $f2       ; MOV $f2,#reg
    .byte $8f, val, $f3       ; MOV $f3,#val
.endmacro

; Expand once after game logic, immediately before the game's pitch tables.
.macro audio_driver
upload:
    lda #$aa
    awaitPort
    ldx #$0200
    stx $2142
    lda #1
    sta $2141
    lda #$cc
    sta $2140
    awaitPort
    ldx #0
sendbyte:
    lda program,x
    sta $2141
    txa
    sta $2140
    awaitPort
    inx
    cpx #(programEnd-program)
    bne sendbyte
    ldx #$0204
    stx $2142
    stz $2141
    lda #(programEnd-program+1)
    sta $2140
    rts

program:
    .word $200+(wave-program), $200+(wave-program)
    .byte $8f,$30,$f1         ; MOV $f1,#$30 : clear inbound latches
    dsp $6c,$20               ; echo writes disabled
    dsp $2d,0                 ; no pitch modulation
    dsp $3d,0                 ; no noise
    dsp $4d,0                 ; no echo
    dsp $2c,0
    dsp $3c,0
    dsp $5c,0                 ; release KOFF
    dsp $5d,2                 ; sample directory page
    dsp $0c,90                ; stereo master
    dsp $1c,90
    dsp $00,85                ; stereo voice 0
    dsp $01,85
    dsp $04,0                 ; source index
    dsp $05,$af               ; plucked envelope
    dsp $06,$14
listen:
    .byte $e4,$f4             ; MOV A,$f4
    .byte $f0,< (listen-(*+1)) ; BEQ listen
    .byte $8f,2,$f2,$fa,$f5,$f3 ; MOV $f2,#2 / MOV $f3,$f5
    .byte $8f,3,$f2,$fa,$f6,$f3 ; MOV $f2,#3 / MOV $f3,$f6
    dsp $4c,1                 ; key on voice 0
release:
    .byte $e4,$f4
    .byte $d0,< (release-(*+1)) ; BNE release
    .byte $2f,< (listen-(*+1))  ; BRA listen
wave:
    ; Original looping BRR pulse, filter zero, range 11
    .byte $b3,$03,$56,$76,$53,$0d,$ba,$9a,$bd
programEnd:
.assert programEnd-program < 254, error, "IPL block too large"

.endmacro

; The 32-step sequence loops using a byte offset into 16-bit pitches.
.macro sequencer frames
    .assert frames >= 1 .and frames <= 255, error, "invalid tempo"
    .assert chime-music = 64, error, "expected 32 music pitches"
    .assert *-chime = 6, error, "expected three pickup pitches"
song:
    inc beat
    lda beat
    cmp #frames
    bne @end
    stz beat
    lda note
    tay
    inc note
    inc note
    lda note
    and #63
    sta note
    ldx music,y
    beq @end
    stx $2141
    lda #1
    sta $2140
@end:
    rts
.endmacro
