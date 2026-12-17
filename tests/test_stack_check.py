import unittest
from unittest.mock import Mock, patch

from tools import stack_check as probe


class StackTests(unittest.TestCase):
    def test_window(self):
        blank = bytes([85])*256
        self.assertEqual(probe.depth(blank, 85), 0)
        self.assertEqual(probe.depth(blank[:252]+b'aUUz', 85), 4)
        self.assertEqual(probe.depth(bytes(256), 85), 256)
        with self.assertRaises(ValueError):
            probe.depth(blank[:-1], 85)

    def test_missing_region(self):
        core = Mock()
        core.retro_get_memory_size.return_value = 0
        with self.assertRaisesRegex(ValueError, 'size'):
            probe.stack_pointer(core)
        core.retro_get_memory_data.assert_not_called()
        core.retro_get_memory_size.return_value = 131072
        core.retro_get_memory_data.return_value = None
        with self.assertRaisesRegex(ValueError, 'Missing'):
            probe.stack_pointer(core)

    def test_guard_before_native_load(self):
        with patch.object(probe.emulation, 'Emulator') as emulator:
            with self.assertRaises(ValueError):
                probe.worker('bsnes', 'assembly', 85, bytes(32768))
            emulator.assert_not_called()

    def test_complementary_patterns_and_failures(self):
        runs = [dict(fill=f, frames=10, pcm='p', video='v', deepest=d)
                for f,d in [(None,None), (85,3), (170,4)]]
        self.assertEqual(probe.summarize(runs), 4)
        with self.assertRaises(ValueError):
            probe.summarize(runs[1:])
        for change in [dict(video='x'), dict(pcm='x'), dict(frames=9), dict(deepest=256)]:
            with self.assertRaises(ValueError):
                probe.summarize(runs[:2]+[{**runs[-1], **change}])
