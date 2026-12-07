# ratios: loc_comments=31:1 imports_exports=7:1 calls_definitions=17:3
"""An independent C++ checkout must provide both the pinned revision and codec bytes."""
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import qualify_source_files as qualification


class CppProducerPinTests(unittest.TestCase):
    def test_changed_adjacent_codec_directs_caller_to_pinned_checkout(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            path = repo / qualification.CPP_PRODUCER["path"]
            path.parent.mkdir(parents=True)
            path.write_text("changed codec\n")
            with patch.object(qualification, "ROOT", repo / "research/rust-gonol"):
                with self.assertRaisesRegex(ValueError, "pinned bytes; pass --cpp-checkout"):
                    qualification.FileForge(None)

    def test_matching_file_at_unrelated_commit_refuses(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            path = repo / qualification.CPP_PRODUCER["path"]
            path.parent.mkdir(parents=True)
            path.write_text("fixture codec\n")
            subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.email=fixture@example.invalid",
                            "-c", "user.name=Fixture", "-c", "commit.gpgsign=false",
                            "commit", "--quiet", "-m", "fixture"], check=True)
            with patch.dict(qualification.CPP_PRODUCER, sha256=sha256(path.read_bytes()).hexdigest()):
                with self.assertRaisesRegex(ValueError, "incorrect C[+][+] producer commit"):
                    qualification.FileForge(repo)
# ratios: loc_comments=31:1 imports_exports=7:1 calls_definitions=17:3
