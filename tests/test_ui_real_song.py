#20261210_kpopmodder: 사용자가 지정한 실곡을 실제 Tk 선택·채보·저장 이벤트 경로로 검증한다.
import gc
import hashlib
import os
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from autoscore.ui import TranscriptionWindow


@unittest.skipUnless(all(os.environ.get("AUTOSCORE_E2E_" + key) for key in ("SVP","WAV","OUTPUT")),
                     "실곡의 두 입력과 별도 검증 결과 폴더 지정 필요")
class RealSongGuiTest(unittest.TestCase):
    def test_actual_song_through_gui(self):
        from autoscore.pipeline import transcribe
        source, original, output = (Path(os.environ["AUTOSCORE_E2E_" + key]).resolve()
                                    for key in ("SVP","WAV","OUTPUT"))
        output.mkdir(parents=True, exist_ok=True)
        def digest(path):
            with path.open("rb") as stream:
                sha = hashlib.sha256()
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    sha.update(block)
            return sha.hexdigest()
        original_hashes = [digest(p) for p in (source, original)]
        root = tk.Tk()
        self.addCleanup(gc.collect)
        app = TranscriptionWindow(root, transcribe, output)
        self.addCleanup(app.close)
        with patch("tkinter.filedialog.askopenfilename", side_effect=[str(source),str(original)]):
            app.pickers["svp"].invoke()
            app.pickers["wav"].invoke()
        app.start_button.invoke()
        deadline = time.monotonic() + 1800
        while app.job is not None and time.monotonic() < deadline:
            root.update()
            time.sleep(.04)
        self.assertIsNone(app.job, "실곡 처리 대기 시간 초과")
        self.assertIsNotNone(app.result, app.status.get())
        self.assertGreaterEqual(len(app.playback.sources), 3)
        self.assertTrue(Path(app.result["report_path"]).is_file())
        self.assertEqual(app.progress.get(), 1)
        if app.result["reviews"]:
            app.results.table.selection_set("0")
            root.update()
            self.assertAlmostEqual(app.playback.cursor.get(), app.result["reviews"][0]["start"], places=2)
        # 같은 시점에서 원본·수정 전·수정 후·개별 성부를 실제 Windows 재생 장치로 열어 본다.
        player = app.playback
        first = min(player.cursor.get(), max(0, player.duration - .3))
        player.select_interval(first, first + .20)
        player.repeat.set(True)
        for label in player.sources:
            player.selector.set(label)
            player.selector.event_generate("<<ComboboxSelected>>")
            root.update()
            self.assertEqual(player.choice.get(), label)
            self.assertAlmostEqual(float(player.start_text.get()), first, places=3)
            self.assertAlmostEqual(float(player.end_text.get()), first + .2, places=3)
            player.play_button.invoke()
            self.assertIsNotNone(player._timer, player.notice.get())
            self.assertTrue(player.player.playing(), label)
            until = time.monotonic() + .34
            while time.monotonic() < until:
                root.update()
                time.sleep(.01)
            self.assertIsNotNone(player._timer, player.notice.get())
            self.assertLessEqual(player.cursor.get(), first + .21)
            player.stop()
        player.close()
        run_dir = Path(app.result["svp_path"]).parent
        for button, key in [(app.save_svp, "svp_path"), (app.save_report, "report_path")]:
            generated = Path(app.result[key])
            saved = run_dir / ("GUI 저장 " + generated.name)
            with patch("tkinter.filedialog.asksaveasfilename", return_value=str(saved)):
                button.invoke()
            self.assertEqual(digest(saved), digest(generated))
        self.assertEqual(original_hashes, [digest(p) for p in (source, original)])
        print("GUI E2E output:", app.result["svp_path"], app.result["stats"], flush=True)
