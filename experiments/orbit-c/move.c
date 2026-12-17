/* Orbit Drop's horizontal controls. The ship starts even and moves by two. */
#define SHIP_X (*(volatile unsigned char *)0x0000)
#define HELD   (*(volatile unsigned char *)0x0007)
#define RIGHT  0x01
#define LEFT   0x02

void move(void)
{
    if (HELD & RIGHT) {
        if (SHIP_X < 240)
            SHIP_X += 2;
    } else if ((HELD & LEFT) && SHIP_X != 0) {
        SHIP_X -= 2;
    }
}
