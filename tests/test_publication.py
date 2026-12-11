#20261210_kpopmodder: 취소 후 잔여 파일과 Windows Studio에서 결과를 읽지 못했던 ACL 회귀를 검사한다.
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from autoscore.publication import result_directory


class PublicationTests(unittest.TestCase):
    def test_failed_job_does_not_publish(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(InterruptedError):
                with result_directory(root, uuid4().hex) as (staging, final):
                    (staging / "pending.svp").write_bytes(b"temporary")
                    raise InterruptedError()
            self.assertFalse(final.exists())
            self.assertEqual(list(root.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "Windows ACL")
    def test_result_directory_inherits_output_permissions(self):
        with TemporaryDirectory() as tmp:
            with result_directory(Path(tmp), uuid4().hex) as (staging, final):
                (staging / "result.svp").write_bytes(b"ready")
            check = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command",
                 "([IO.Directory]::GetAccessControl($env:AUTOSCORE_ACL_RESULT)).AreAccessRulesProtected"],
                env={**os.environ, "AUTOSCORE_ACL_RESULT": str(final)}, check=True,
                capture_output=True, text=True, timeout=20)
            self.assertEqual(check.stdout.strip(), "False")
            self.assertEqual((final / "result.svp").read_bytes(), b"ready")
