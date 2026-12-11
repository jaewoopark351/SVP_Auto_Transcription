#20261210_kpopmodder: 합성 화음과 마지막 구간을 실제 CPU 모델·저장·재열기 경로로 검증한다.
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import soundfile as sf

from autoscore.analysis import analyze
from autoscore.pipeline import transcribe
from autoscore.svp import load, score_notes


def tone(audio, rate, start, end, pitch, gain):
    left, right = round(rate * start), round(rate * end)
    seconds = np.arange(right - left) / rate
    phase = (2 * np.pi * 440 * 2 ** ((pitch - 69) / 12)) * seconds
    envelope = np.clip(np.minimum(seconds, end - start - seconds) / 0.025, 0, 1)
    audio[left:right] += gain * envelope * (np.sin(phase) + 0.23 * np.sin(2 * phase))


class AudioPipelineTests(unittest.TestCase):
    def test_real_onnx_chord_sustain_and_last_note(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            rate = 22050
            audio = np.zeros(rate * 5, dtype=np.float32)
            tone(audio, rate, 0.28, 3.12, 77, 0.31)
            for start, pitch in [(0.32, 62), (1.22, 65), (2.16, 67)]:
                tone(audio, rate, start, start + 0.84, pitch, 0.34)
            tone(audio, rate, 4.40, 4.98, 72, 0.39)
            wav_path = folder / "두 성부.wav"
            sf.write(wav_path, audio, rate)
            src = folder / "합성.svp"
            q = 705600000
            note = {"onset": round(0.28 * 2 * q), "duration": round(2.84 * 2 * q),
                    "pitch": 78, "lyrics": "유지", "phonemes": "keep"}
            src.write_text(json.dumps({"version": 204, "time": {"tempo": [{"position": 0, "bpm": 120}]},
                "tracks": [{"mainGroup": {"uuid": "group", "notes": [note]},
                            "mainRef": {"groupID": "group"}, "groups": []}], "library": []}), encoding="utf-8")
            result = transcribe(src, wav_path, folder / "결과")
            report = json.loads(Path(result["report_path"]).read_text(encoding="utf-8"))
            scored = score_notes(load(result["svp_path"]))
            self.assertEqual(report["verification"]["protected_field_differences"], 0)
            self.assertEqual(report["model"]["provider"], "CPUExecutionProvider")
            self.assertTrue(any(n["track"] == 0 and n["pitch"] == 77
                                and n["end"] - n["start"] > 2.7 for n in scored))
            moving = [n for n in scored if n["track"] != 0 and n["pitch"] in (62, 65, 67)]
            self.assertEqual([n["pitch"] for n in moving], [62, 65, 67])
            self.assertEqual(len({n["track"] for n in moving}), 1)
            self.assertTrue(any(n["pitch"] == 72 and n["end"] > 4.80 for n in scored))
            self.assertTrue(all(Path(p).is_file() for p in result["previews"].values()))

    def test_silent_wav_and_cancel(self):
        with TemporaryDirectory() as td:
            wav_path = Path(td) / "침묵.wav"
            sf.write(wav_path, np.zeros(44100, dtype=np.float32), 22050)
            notes, audio, _ = analyze(wav_path, lambda *_: None, lambda: False)
            self.assertEqual(notes, [])
            self.assertEqual(audio["duration"], 2.0)
            with self.assertRaises(InterruptedError):
                analyze(wav_path, lambda *_: None, lambda: True)
