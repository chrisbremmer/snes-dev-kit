"""Compile the native host against a scripted libretro callback sequence."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ROOT / 'toolchains/bsnes-mercury/target-libretro'

HARNESS = r"""
#include <assert.h>
#include "core.c"

void retro_set_environment(retro_environment_t cb) {}
void retro_set_video_refresh(retro_video_refresh_t cb) {}
void retro_set_audio_sample(retro_audio_sample_t cb) {}
void retro_set_audio_sample_batch(retro_audio_sample_batch_t cb) {}
void retro_set_input_poll(retro_input_poll_t cb) {}
void retro_set_input_state(retro_input_state_t cb) {}
void retro_init(void) {}
bool retro_load_game(const struct retro_game_info *game) { return false; }
void retro_set_controller_port_device(unsigned port, unsigned device) {}
void retro_get_system_av_info(struct retro_system_av_info *info) {}
void *retro_get_memory_data(unsigned id) { return NULL; }
size_t retro_get_memory_size(unsigned id) { return 0; }

static uint16_t image[224][256] = {{42}};
static int16_t pcm[4096] = {-4, 7};

void retro_run(void) {
    if (buttons == 0) return;
    if (buttons == 1) video(NULL, 256, 224, 512);
    else video(image, 256, 224, 512);
    if (buttons == 3) assert(batch(pcm, 2049) == 0);
    if (buttons == 4 || buttons == 5) {
        assert(batch(pcm, 2048) == 2048);
        if (buttons == 5) sample(1, 2);
    }
    if (buttons == 6) assert(batch(NULL, 1) == 0);
}

int main(void) {
    static unsigned char out[sizeof screen + sizeof sound];
    assert(step(1, out) == 0);
    assert(step(2, out) == sizeof screen);
    memset(out, 0, sizeof out);
    assert(step(1, out) == sizeof screen);
    assert(memcmp(out, image, sizeof image) == 0);
    assert(step(0, out) == 0);
    assert(step(3, out) == -1);
    assert(step(4, out) == sizeof out);
    assert(memcmp(out + sizeof screen, pcm, sizeof pcm) == 0);
    assert(step(5, out) == -1);
    assert(step(6, out) == -1);
    assert(step(2, out) == sizeof screen);
}
"""


class NativeHostTest(unittest.TestCase):
    @unittest.skipUnless((INCLUDE / 'libretro.h').is_file(), 'Run tools/setup.sh')
    def test_callback_sequence(self):
        with tempfile.TemporaryDirectory() as tmp:
            program = Path(tmp) / 'check'
            subprocess.run(['clang', '-std=c11', '-Wall', '-Werror', '-I', INCLUDE,
                            '-I', ROOT / 'tools', '-x', 'c', '-', '-o', program],
                           input=HARNESS, text=True, timeout=30, check=True)
            subprocess.run([program], timeout=10, check=True)
