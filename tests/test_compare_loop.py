import unittest

from tools import compare_loop as probe


class OrbitPhysicsTests(unittest.TestCase):
    def test_pcm_comparison_includes_both_channels_and_trailing_samples(self):
        meta = dict(rate=32040, peak=3, stereo_frames=2, pcm_sha256='example')
        result = probe.compare_audio((meta, bytes(8)), (meta, bytes(6) + b'X' + bytes(5)))
        self.assertEqual(result['first_changed_stereo_frame'], 1)
        self.assertEqual(result['different_overlap_samples'], 1)
        self.assertEqual(result['unpaired_samples'], 2)

    def test_reject_unknown_compiler_output(self):
        with self.assertRaisesRegex(ValueError, 'Review generated'):
            probe.variant({}, b'ldx #0')

    def test_reject_missing_or_duplicate_hook(self):
        for source in [b'', b'jsr draw\njsr draw\n']:
            with self.assertRaises(ValueError):
                probe.replace_once(source, b'jsr draw\n', b'guard')

    def test_boundary_route(self):
        steps = probe.route()
        self.assertEqual(steps[:len(probe.ROUTE)], probe.ROUTE)
        self.assertEqual(sum(n for _, _, n in steps), 1098)
        self.assertEqual(len(set(scene for scene, _, _ in steps)), len(steps))
        for x, caught in probe.EDGES:
            self.assertEqual(caught, abs(x - 184) <= 12)
            pad, frames = next((p, n) for label, p, n in steps if label == f'move{x}')
            self.assertEqual(max(0, min(240, 120 + frames * (2 if pad == 128 else -2))), x)

    @unittest.skipUnless(probe.COMPILER.is_file(), "Optional cc65 compiler required")
    def test_exact_builds(self):
        files = probe.sdk.project_sources(probe.sdk.TEMPLATES["orbit"])
        source = (probe.sdk.KIT / "experiments/orbit-c/loop.c").read_bytes()
        pair, listing = probe.compile_pair(files, source)
        self.assertEqual(probe.sha(listing), probe.LISTING)
        for name, digest, code in [('assembly', probe.REFERENCE, 21679),
                                   ('hybrid', probe.CANDIDATE, 21748)]:
            data, usage = pair[name]
            self.assertEqual(probe.sdk.inspect_rom(data)['sha256'], digest)
            self.assertEqual(usage['code_bytes'], code)
