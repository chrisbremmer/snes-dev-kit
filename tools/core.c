// A single libretro game per process. Only accept the demo's progressive frames.
#include "libretro.h"
#include <string.h>
static unsigned buttons;
static uint16_t screen[224][256];
static int16_t sound[4096];
static size_t samples;
static bool valid;
static bool video_called;
static bool audio_failed;
static bool started;

static bool environment(unsigned cmd, void *data) {
    return cmd == RETRO_ENVIRONMENT_SET_PIXEL_FORMAT &&
           *(enum retro_pixel_format *)data == RETRO_PIXEL_FORMAT_RGB565;
}
static void video(const void *data, unsigned w, unsigned h, size_t pitch) {
    // A NULL callback duplicates a previous image. No callback cannot do so.
    video_called = true;
    if (!data) return;
    valid = (w == 256 || w == 512) && (h == 224 || h == 448) && pitch >= w*2;
    if (!valid) return;
    for (unsigned y = 0; y < 224; ++y) {
        const uint16_t *row = (const void *)((const char *)data + y*(h/224)*pitch);
        for (unsigned x = 0; x < 256; ++x) screen[y][x] = row[x*(w/256)];
    }
}
static size_t batch(const int16_t *data, size_t n) {
    if (!n) return 0;
    if (!data || n > 2048 - samples) {
        audio_failed = true;
        return 0;
    }
    memcpy(sound + samples*2, data, n*4);
    samples += n;
    return n;
}
static void sample(int16_t l, int16_t r) { batch((int16_t[]){l,r}, 1); }
static void poll(void) {}
static int16_t state(unsigned port, unsigned device, unsigned index, unsigned id) {
    return !port && device == RETRO_DEVICE_JOYPAD && !index && id < 16 && (buttons & (1u << id));
}
int boot(const void *rom) {
    struct retro_game_info game = {"reef.sfc", rom, 32768, NULL};
    struct retro_system_av_info av;
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_audio_sample(sample);
    retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);
    retro_set_input_state(state);
    retro_init();
    if (!retro_load_game(&game)) return 0;
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    retro_get_system_av_info(&av);
    return (int)(av.timing.sample_rate + 0.5);
}
// Copy only the probe's exact SRAM region. Never expose a core-owned pointer.
int copy_sram(void *buffer, size_t size, int restore) {
    if (retro_get_memory_size(RETRO_MEMORY_SAVE_RAM) != size) return 0;
    if (!size) return !restore;
    if (!buffer || size != 2048 || (restore && started)) return 0;
    void *ram = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
    if (!ram) return 0;
    if (restore) memcpy(ram, buffer, size);
    else memcpy(buffer, ram, size);
    return 1;
}
int step(unsigned pad, void *out) {
    started = true;
    video_called = false;
    audio_failed = false;
    samples = 0;
    buttons = pad;
    retro_run();
    if (audio_failed) return -1;
    if (!video_called || !valid) return 0;
    memcpy(out, screen, sizeof screen);
    memcpy((char *)out + sizeof screen, sound, samples*4);
    return sizeof screen + samples*4;
}
