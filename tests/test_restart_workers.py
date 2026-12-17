"""Exercise real process exits with only private mock databases."""
import multiprocessing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.restart_mock import exercise, finish, initialize, recover, transfer


class WorkerTests(unittest.TestCase):
    def test_fault_matrix(self):
        for mode, exit_code, writes, state in [
                ("none", 0, 1, "match"), ("lost-ack", 73, 1, "match"),
                ("partial", 73, 1, "mismatch"), ("before", 73, 0, "missing")]:
            with self.subTest(mode=mode):
                report = exercise(b"original fixture", mode)
                self.assertTrue(report["simulation"])
                self.assertEqual(report["writer_exit"], exit_code)
                self.assertEqual(report["simulated_writes"], writes)
                receipt = report["inspection"]
                self.assertEqual(receipt["transfer"], "uncertain" if exit_code else "acknowledged")
                self.assertEqual(receipt["readback"], state)
                self.assertEqual(receipt["boot"], "untested")
                self.assertEqual(receipt["gameplay"], "untested")

    def test_approval_spent_even_when_crash_precedes_write(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            data = b"original"
            review = initialize(folder, data)
            worker = multiprocessing.get_context("spawn").Process(
                target=transfer, args=(folder, review, data, "before"))
            worker.start()
            finish(worker, 73)
            self.assertEqual(recover(folder, review.operation).readback, "missing")
            with self.assertRaises(ValueError):
                transfer(folder, review, data)
            self.assertEqual(recover(folder, review.operation).readback, "missing")
