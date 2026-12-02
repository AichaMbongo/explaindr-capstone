import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import workflow_help


class WorkflowSourceTests(unittest.TestCase):
    def test_current_implementation_matches_reference_hashes(self):
        self.assertTrue(workflow_help.verified(workflow_help.references()))

    def test_changed_missing_or_outside_source_fails_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "component.jsx"
            source.write_bytes(b"verified implementation")
            bank = {"implementation_files": {"component.jsx": hashlib.sha256(source.read_bytes()).hexdigest()}}
            with patch.object(workflow_help, "ROOT", root):
                self.assertTrue(workflow_help.verified(bank))
                source.write_bytes(b"changed implementation")
                self.assertFalse(workflow_help.verified(bank))
                source.unlink()
                self.assertFalse(workflow_help.verified(bank))
                self.assertFalse(workflow_help.verified({"implementation_files": {"../other": "x"}}))
                self.assertFalse(workflow_help.verified({"implementation_files": {}}))


if __name__ == "__main__":
    unittest.main()
