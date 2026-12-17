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

; SPC700 machine code. $0200 directory, $0204 entry point.
.macro dsp reg, val
    .byte $8f, reg, $f2       ; MOV $f2,#reg
    .byte $8f, val, $f3       ; MOV $f3,#val
.endmacro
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

; Pitch = round(hz * 4096 * 16 / 32000)
music:
    .word 402,804,0,1204,0,804,1012,0,451,902,0,1350,1204,0,902,0
    .word 338,675,804,1012,0,804,675,0,301,602,804,902,1204,0,902,0
chime:
    .word 1607,2025,2408
song:
    inc beat
    lda beat
    cmp #12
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
