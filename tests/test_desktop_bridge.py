#20261210_kpopmodder: 데스크톱 파일 선택·복원 검증·저장 보호와 작업 수명 경계를 확인한다.
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import unittest
from unittest.mock import Mock
from uuid import uuid4

from autoscore.desktop.bridge import DesktopBridge
from autoscore.reporting.files import fingerprint


#20261210_kpopmodder: 채보기가 게시하는 폴더·파일·지문 구조를 임시 경로에서 재현한다.
class DesktopBridgeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.svp = self.root / "노래.svp"
        self.wav = self.root / "노래.wav"
        self.svp.write_bytes(b"score")
        self.wav.write_bytes(b"audio")
        self.job_id = uuid4().hex
        self.run_dir = self.root / "outputs" / f"transcription-{self.job_id[:12]}"
        self.run_dir.mkdir(parents=True)
        self.output = self.run_dir / "노래_다중트랙.svp"
        self.output.write_bytes(b"result")
        preview = self.run_dir / "after.wav"
        preview.write_bytes(b"guide")
        self.report = self.run_dir / "report.json"
        self.result = dict(svp_path=str(self.output), report_path=str(self.report),
                           original_wav=str(self.wav), previews={"전체": str(preview)}, reviews=[],
                           stats=dict(corrected_notes=0, new_notes=0, new_tracks=0,
                                      review_count=0, review_duration=0))
        self.data = dict(job_id=self.job_id, result=self.result, verification={"status": "PASS"},
                         inputs=dict(svp=fingerprint(self.svp), wav=fingerprint(self.wav)))
        self.write_report()

    def write_report(self):
        self.report.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")

    def create_bridge(self, report=None):
        bridge = DesktopBridge(self.root, self.svp, self.wav, report)
        self.addCleanup(bridge._shutdown)
        bridge._dialogs = Mock()
        return bridge

    def test_resume_only_on_explicit_request_and_matching_inputs(self):
        self.assertEqual(self.create_bridge().snapshot()["phase"], "idle")
        done = self.create_bridge(self.report).snapshot()
        self.assertEqual((done["phase"], done["jobId"], done["result"]), ("done", self.job_id, self.result))
        self.wav.write_bytes(b"edited")
        stale = self.create_bridge(self.report).snapshot()
        self.assertEqual(stale["phase"], "idle")
        self.assertIsNone(stale["result"])
        self.assertIn("지문", stale["message"])

    def test_foreign_preview_or_job_id_cannot_restore(self):
        self.result["previews"]["전체"] = str(self.wav)
        self.write_report()
        self.assertIsNone(self.create_bridge(self.report).snapshot()["result"])
        self.result["previews"]["전체"] = str(self.run_dir / "after.wav")
        self.data["job_id"] = uuid4().hex
        self.write_report()
        self.assertIsNone(self.create_bridge(self.report).snapshot()["result"])

    def test_malformed_review_reasons_cannot_restore(self):
        self.result["reviews"] = [dict(start=1, end=2, reason="uncertain", reasons="wrong type")]
        self.result["stats"].update(review_count=1, review_duration=1)
        self.write_report()
        self.assertIsNone(self.create_bridge(self.report).snapshot()["result"])

    def test_cancelled_dialog_preserves_result_and_new_input_releases_it(self):
        bridge = self.create_bridge(self.report)
        bridge._dialogs.choose.return_value = None
        self.assertEqual(bridge.choose("wav")["result"], self.result)
        bridge._dialogs.choose.return_value = self.root
        state = bridge.choose("output")
        self.assertEqual((state["result"], state["output"]), (self.result, str(self.root)))
        self.assertEqual(bridge._audio_path("original"), self.wav)
        self.assertEqual(bridge._audio_path("전체"), self.run_dir / "after.wav")
        with self.assertRaises(ValueError):
            bridge.audio_wave(str(self.wav))
        next_wav = self.root / "다른 곡.wav"
        next_wav.write_bytes(b"other audio")
        bridge._dialogs.choose.return_value = next_wav
        state = bridge.choose("wav")
        self.assertEqual((state["wav"], state["phase"], state["result"]), (str(next_wav), "idle", None))
        with self.assertRaises(ValueError):
            bridge.audio_wave("전체")

    def test_exports_selected_kind_without_overwriting_existing_files(self):
        bridge = self.create_bridge(self.report)
        bridge._dialogs.save.return_value = None
        self.assertEqual(bridge.export_file("report")["result"], self.result)
        bridge._dialogs.save.return_value = self.svp
        with self.assertRaises(ValueError):
            bridge.export_file("svp")
        self.assertEqual(self.svp.read_bytes(), b"score")
        target = self.root / "검토본"
        bridge._dialogs.save.return_value = target
        state = bridge.export_file("svp")
        self.assertIn(str(target.with_suffix(".svp")), state["message"])
        self.assertEqual(target.with_suffix(".svp").read_bytes(), b"result")
        with self.assertRaises(FileExistsError):
            bridge.export_file("svp")
        bridge._dialogs.save.return_value = self.root / "보고서.json"
        bridge.export_file("report")
        self.assertEqual(bridge._dialogs.save.return_value.read_bytes(), self.report.read_bytes())

    def test_cancel_waits_for_worker_without_publishing_old_result(self):
        bridge = self.create_bridge(self.report)
        started, release = Event(), Event()

        def run(*inputs, progress, cancelled):
            progress(0.4, "테스트 분석")
            started.set()
            if not release.wait(5):
                raise RuntimeError("테스트 워커 대기 시간 초과")
            if cancelled():
                raise InterruptedError("취소 완료")
            return self.result

        bridge._run = run
        first = bridge.start()
        self.assertTrue(started.wait(2))
        self.assertEqual(first["phase"], "running")
        self.assertIsNone(first["result"])
        self.assertEqual(bridge.snapshot()["progress"], 0.4)
        with self.assertRaises(RuntimeError):
            bridge.choose("svp")
        with self.assertRaises(RuntimeError):
            bridge.start()
        self.assertEqual(bridge.cancel()["phase"], "cancelling")
        release.set()
        bridge._state.finish()
        self.assertEqual(bridge.snapshot()["phase"], "cancelled")
        restarted = bridge.start()
        bridge._state._thread.join(2)
        self.assertNotEqual(restarted["jobId"], first["jobId"])
        self.assertEqual(bridge.snapshot()["phase"], "done")
        self.assertEqual(bridge.snapshot()["result"], self.result)

    def test_modal_blocks_run_and_close_during_export_skips_copy(self):
        bridge = self.create_bridge(self.report)
        entered, release = Event(), Event()
        target = self.root / "닫은 뒤.svp"

        def save(*_):
            entered.set()
            release.wait(5)
            return target

        bridge._dialogs.save.side_effect = save
        thread = Thread(target=bridge.export_file, args=("svp",))
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            with self.assertRaises(RuntimeError):
                bridge.start()
            bridge._shutdown()
        finally:
            release.set()
            thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertFalse(target.exists())
