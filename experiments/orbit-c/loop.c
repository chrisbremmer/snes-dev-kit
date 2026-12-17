/* Active Orbit Drop physics. Direct-page layout is specific to this experiment. */
#define BYTE(addr) (*(volatile unsigned char *)(addr))
#define Y      BYTE(1)
#define X      BYTE(2)
#define SCORE  BYTE(3)
#define SCREEN BYTE(4)
#define HELD   BYTE(7)
#define WIN    0x20
#define LOSS   0x24

/* Return an event for the assembly sound driver. */
unsigned char physics(void)
{
    if (HELD & 1) {
        if (X < 240)
            X += 2;
    } else if ((HELD & 2) && X != 0) {
        X -= 2;
    }

    Y += 2;
    if (Y < 172)
        return 0;

    if ((SCORE == 0 && (X < 172 || X > 196)) ||
        (SCORE == 1 && (X < 44 || X > 68)) ||
        (SCORE == 2 && (X < 140 || X > 164))) {
        SCREEN = LOSS;
        return 2;
    }
    Y = 12;
    ++SCORE;
    if (SCORE == 3)
        SCREEN = WIN;
    return 1;
}
