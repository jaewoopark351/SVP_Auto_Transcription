#20261210_kpopmodder: WAV 시각 정렬과 작업 취소·재시작, GUI 저장 후 원본 보존을 검사한다.
import gc
import tempfile
import threading
import time
import tkinter as tk
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

from autoscore.preview import render_previews
from autoscore.ui import TranscriptionWindow
from autoscore.ui.export import save_copy
from autoscore.ui.results_panel import _reason_text


def spin(root, predicate, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("GUI 이벤트 대기 시간 초과")


class PreviewTest(unittest.TestCase):
    def test_time_alignment_and_voice_frequencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = [{"track": 1, "start": 3.25, "end": 3.75, "pitch": 69}]
            new = [dict(source[0], pitch=72), dict(source[0], track=3, pitch=64)]
            outputs = render_previews(tmp, source, new, 1.0, 3.0)
            self.assertEqual(len(outputs), 4)
            for name, hz in [("수정 전 · 전체 음표",440), ("수정 후 · 트랙 2",523.25), ("수정 후 · 트랙 4",329.63)]:
                with wave.open(outputs[name]) as wav:
                    rate = wav.getframerate()
                    data = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
                self.assertEqual(len(data), rate)
                self.assertFalse(np.any(data[:rate//4]))
                self.assertFalse(np.any(data[3*rate//4:]))
                segment = data[rate//3:2*rate//3]
                freq = np.argmax(np.abs(np.fft.rfft(segment))) * rate / len(segment)
                self.assertAlmostEqual(hz, freq, delta=3.1)

    def test_copy_preserves_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "result.svp"
            original = Path(tmp) / "original.svp"
            source.write_bytes(b"result")
            original.write_bytes(b"original")
            with self.assertRaises(ValueError):
                save_copy(source, original, [original])
            with self.assertRaises(FileExistsError):
                save_copy(source, original)
            self.assertEqual(original.read_bytes(), b"original")


class GuiTest(unittest.TestCase):
    def test_review_labels_and_fallback(self):
        reasons = ["ambiguous_pitch", "weak_candidate", "future_reason"]
        row = dict(reason=" · ".join(reasons), reasons=reasons)
        self.assertEqual(_reason_text(row), "여러 음높이가 비슷한 근거로 검출됨 · 새 음표를 추가할 근거가 약함 · 추가 검토 필요 (future reason)")
        self.assertEqual(row["reasons"], reasons)

    def test_gui_job_cancel_retry_and_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            # Tk 변수·위젯의 순환 참조를 첫 GUI 테스트의 메인 스레드에서 정리한다.
            # 다음 실곡 테스트의 추론 워커에서 Tcl 소멸자가 호출되는 일을 방지한다.
            self.addCleanup(gc.collect)
            work = Path(tmp)
            source = work / "원본.svp"
            source.write_bytes(b"original")
            original = work / "원곡.wav"
            with wave.open(str(original), "wb") as writer:
                writer.setparams((1,2,8000,0,"NONE",""))
                writer.writeframes(bytes(2*8000))
            started = threading.Event()
            attempts = []

            def pipeline(svp, wav, out, *, progress, cancelled):
                self.assertEqual((svp, wav, out), (source, original, work))
                attempts.append(svp)
                progress(0.12, "분석 중")
                started.set()
                if len(attempts) == 1:
                    for _ in range(200):
                        if cancelled():
                            raise InterruptedError("테스트 취소")
                        time.sleep(0.01)
                    raise AssertionError("취소 신호 누락")
                target = out / "score.svp"
                target.write_bytes(b"verified")
                report = out / "report.json"
                report.write_text("{}",encoding="utf-8")
                return dict(svp_path=str(target), report_path=str(report), original_wav=str(wav),
                            previews={"수정 후 전체":str(wav)}, reviews=[dict(start=.1,end=.5,reason="성부 판정")],
                            stats=dict(corrected_notes=1,new_notes=2,new_tracks=1,review_count=1,review_duration=.4))

            app = TranscriptionWindow(root, pipeline, work)
            self.addCleanup(app.close)
            with patch("tkinter.filedialog.askopenfilename", side_effect=[str(source),str(original)]):
                app.pickers["svp"].invoke()
                app.pickers["wav"].invoke()
            app.start_button.invoke()
            spin(root, started.is_set)
            app.cancel_button.invoke()
            spin(root, lambda: app.job is None)
            self.assertIn("취소", app.status.get())
            app.start_button.invoke()
            spin(root, lambda: app.job is None)
            self.assertIsNotNone(app.result)
            app.results.table.selection_set("0")
            root.update()
            self.assertAlmostEqual(app.playback.cursor.get(),.1)
            self.assertAlmostEqual(float(app.playback.end_text.get()),.5)
            app.playback.repeat.set(True)
            app.playback.selector.current(1)
            app.playback.selector.event_generate("<<ComboboxSelected>>")
            root.update()
            self.assertEqual(app.playback.choice.get(), "수정 후 전체")
            self.assertEqual((float(app.playback.start_text.get()), float(app.playback.end_text.get())), (.1, .5))
            self.assertAlmostEqual(app.playback.cursor.get(), .1)
            self.assertTrue(app.playback.repeat.get())
            copy = work / "사본.svp"
            with patch("tkinter.filedialog.asksaveasfilename", return_value=str(copy)):
                app.save_svp.invoke()
            self.assertEqual(copy.read_bytes(), b"verified")
            self.assertEqual(source.read_bytes(), b"original")
