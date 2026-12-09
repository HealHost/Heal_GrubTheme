import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from common import atomic_write


class TestAtomicWrite(unittest.TestCase):

    def test_successful_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.cfg"

            path.write_bytes(b"Original configuration")
            path.chmod(0o600)

            atomic_write(path, b"New configuration")

            self.assertEqual(
                path.read_bytes(),
                b"New configuration"
            )

            self.assertEqual(
                path.stat().st_mode & 0o777,
                0o600
            )

    def test_failed_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.cfg"

            path.write_bytes(b"Original configuration")

            with patch(
                "common.os.replace",
                side_effect=OSError("Simulated failure")
            ):
                with self.assertRaises(OSError):
                    atomic_write(
                        path,
                        b"New configuration"
                    )

            self.assertEqual(
                path.read_bytes(),
                b"Original configuration"
            )

            self.assertEqual(
                list(Path(directory).iterdir()),
                [path]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)