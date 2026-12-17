"""One simulated SD slot. No device discovery, mounts, network, or file writes."""
import argparse
import hashlib
import json
import threading
import uuid
from dataclasses import asdict, dataclass, replace
from pathlib import Path

BASELINE = "bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4"
FAULTS = ("none", "before", "partial", "lost-ack", "corrupt")


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Review:
    operation: str
    target: str
    sha256: str
    path: str
    overwrite: str = "forbidden"
    saves: str = "only blank save storage allowed"


@dataclass(frozen=True)
class Receipt:
    review: Review
    received: bool = True
    transfer: str = "uncertain"
    readback: str = "unchecked"
    programming: str = "inapplicable"
    boot: str = "untested"
    gameplay: str = "untested"


class SimulatedSlot:
    def __init__(self):
        self.target = "mock-sd-1"
        self.files = {}
        self.saves = {}
        self._reviews = {}
        self._journal = {}
        self._pending = None
        self._lock = threading.Lock()
        self.write_count = 0

    def _check(self, review):
        if self._pending:
            raise ValueError("inspect the unresolved operation first")
        if not isinstance(self.target, str) or not self.target.strip():
            raise ValueError("missing target identity")
        if self.target != review.target:
            raise ValueError("target changed")
        if self.saves:
            raise ValueError("save risk, no backup capability")
        if any(p.casefold() == review.path.casefold() for p in self.files):
            raise ValueError("would overwrite an existing file")

    def plan(self, rom, expected_sha256):
        if not isinstance(rom, bytes) or not rom or digest(rom) != expected_sha256:
            raise ValueError("expected digest must match immutable input bytes")
        with self._lock:
            sha = digest(rom)
            review = Review(uuid.uuid4().hex, self.target, sha, f"games/SNES/{sha}.sfc")
            self._check(review)
            self._reviews[review.operation] = review
            return review

    def transfer(self, rom, approval, *, fault="none"):
        """The caller must supply the reviewed object as one-time simulated consent."""
        if not isinstance(approval, Review) or fault not in FAULTS:
            raise ValueError("missing approval or invalid scenario")
        with self._lock:
            op = approval.operation
            if self._reviews.pop(op, None) != approval:
                raise ValueError("unknown, altered or consumed approval")
            self._check(approval)
            if not isinstance(rom, bytes) or digest(rom) != approval.sha256:
                raise ValueError("artifact changed")
            result = Receipt(approval)
            if fault == "before":
                result = replace(result, transfer="not-started")
                self._journal[op] = result
                return result
            # Record uncertainty before entering the simulated write boundary.
            self._pending = op
            self._journal[op] = result
            self._reviews.clear()
            self.write_count += 1
            data = rom
            if fault == "partial":
                data = rom[:len(rom)//2]
            elif fault == "corrupt":
                data = bytes([rom[0] ^ 1]) + rom[1:]
            self.files[approval.path] = data
            if fault in ("partial", "lost-ack"):
                return result
            self._journal[op] = replace(result, transfer="acknowledged")
            return self._inspect(op)

    def _inspect(self, operation):
        record = self._journal[operation]
        review = record.review
        if review.target != self.target:
            raise ValueError("cannot verify a different target")
        data = self.files.get(review.path)
        state = "missing" if data is None else (
            "match" if digest(data) == review.sha256 else "mismatch")
        result = replace(record, readback=state)
        self._journal[operation] = result
        if state == "match":
            self._pending = None
        return result

    def recover(self, operation):
        """Inspect the original operation without attempting a second transfer."""
        with self._lock:
            if not self._pending or self._pending != operation:
                raise ValueError("expected the original unresolved operation ID")
            return self._inspect(operation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=FAULTS, default="none")
    args = parser.parse_args()
    # Fixed, project-local input. CLI accepts only the previously reviewed demo digest.
    root = Path(__file__).resolve().parents[1]
    path = root / "build" / "reef.sfc"
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        parser.error("build the local demo first with tools/check.sh")
    with path.open("rb") as source:
        rom = source.read(32769)
    if digest(rom) != BASELINE:
        parser.error("expected the reviewed Reef Run baseline")
    slot = SimulatedSlot()
    review = slot.plan(rom, BASELINE)
    report = {"simulation": True, "review": asdict(review)}
    receipt = slot.transfer(rom, review, fault=args.fault)
    report["receipt"] = asdict(receipt)
    if receipt.transfer == "uncertain":
        receipt = slot.recover(review.operation)
        report["inspection"] = asdict(receipt)
    report["simulated_writes"] = slot.write_count
    print(json.dumps(report, indent=2))
    return 0 if receipt.readback == "match" else 1


if __name__ == "__main__":
    raise SystemExit(main())
