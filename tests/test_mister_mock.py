import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from tools.mister_mock import SimulatedSlot, digest


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.slot = SimulatedSlot()
        self.data = b"fixture"
        self.review = self.plan()

    def plan(self):
        return self.slot.plan(self.data, digest(self.data))

    def send(self, fault="none"):
        return self.slot.transfer(self.data, self.review, fault=fault)

    def test_input_identity_and_approval(self):
        for data in (b"", b"other", bytearray(self.data)):
            with self.assertRaises(ValueError):
                self.slot.plan(data, digest(self.data))
        for approval in (None, replace(self.review, path="../other")):
            with self.assertRaises(ValueError):
                self.slot.transfer(self.data, approval)
        self.review = self.plan()
        with self.assertRaises(ValueError):
            self.slot.transfer(b"changed", self.review)
        self.assertEqual(self.slot.write_count, 0)

    def test_changed_target_and_save_risk(self):
        self.slot.target = "other"
        with self.assertRaises(ValueError):
            self.send()
        self.review = self.plan()
        self.slot.saves["private"] = b"save"
        with self.assertRaises(ValueError):
            self.send()
        with self.assertRaises(ValueError):
            self.plan()
        self.assertEqual(self.slot.saves, {"private": b"save"})
        self.assertFalse(self.slot.files)

    def test_missing_target(self):
        for target in ("", "  ", None, 0):
            self.slot.target = target
            with self.assertRaises(ValueError):
                self.plan()
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.slot.write_count, 0)

    def test_no_overwrite(self):
        self.slot.files[self.review.path.upper()] = b"existing"
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.slot.write_count, 0)

    def test_disconnect_before_any_write(self):
        self.assertEqual(self.send("before").transfer, "not-started")
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.slot.write_count, 0)

    def test_lost_ack_and_recovery(self):
        stale = self.slot.plan(b"other", digest(b"other"))
        receipt = self.send("lost-ack")
        self.assertEqual(receipt.transfer, "uncertain")
        with self.assertRaises(ValueError):
            self.slot.plan(b"other", digest(b"other"))
        with self.assertRaises(ValueError):
            self.slot.recover("wrong")
        self.slot.target = "swapped"
        with self.assertRaises(ValueError):
            self.slot.recover(self.review.operation)
        self.slot.target = self.review.target
        result = self.slot.recover(self.review.operation)
        self.assertEqual(result.readback, "match")
        self.assertEqual(result.transfer, "uncertain")
        for data, approval in ((self.data, self.review), (b"other", stale)):
            with self.assertRaises(ValueError):
                self.slot.transfer(data, approval)
        self.assertEqual(self.slot.write_count, 1)

    def test_bad_readback_quarantines_slot(self):
        for fault in ("partial", "corrupt"):
            slot = SimulatedSlot()
            review = slot.plan(self.data, digest(self.data))
            slot.transfer(self.data, review, fault=fault)
            self.assertEqual(slot.recover(review.operation).readback, "mismatch")
            del slot.files[review.path]
            self.assertEqual(slot.recover(review.operation).readback, "missing")
            with self.assertRaises(ValueError):
                slot.plan(self.data, digest(self.data))
            self.assertEqual(slot.write_count, 1)

    def test_concurrent_requests(self):
        def attempt(_):
            try:
                return self.send()
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            winners = list(filter(None, pool.map(attempt, range(8))))
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.slot.write_count, 1)
        self.assertEqual(winners[0].readback, "match")
        self.assertEqual(winners[0].boot, "untested")
        self.assertEqual(winners[0].gameplay, "untested")
        self.assertEqual(winners[0].programming, "inapplicable")
