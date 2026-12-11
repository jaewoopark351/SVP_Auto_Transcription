#20261210_kpopmodder: 파형의 반대 위상·청크 경계와 재생 장치 스레드·반복 범위를 검증한다.
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, get_ident
import unittest

import numpy as np
import soundfile as sf

from autoscore.desktop.playback import Playback
from autoscore.desktop.waveform import WaveformCache


#20261210_kpopmodder: 실제 장치 시간을 기다리지 않고 한 구간의 재생 완료를 재현한다.
class RecordingDevice:
    def __init__(self):
        self.owner = get_ident()
        self.finished = Event()
        self.calls = []
        self.duration = 3.0

    def record(self, method, *args):
        if get_ident() != self.owner:
            raise RuntimeError("재생 장치 소유 스레드가 변경됐습니다.")
        self.calls.append((method, *args))

    def open(self, path):
        self.record("open", path)

    def play(self, start, end):
        self.record("play", start, end)
        self.finished.clear()

    def playing(self):
        self.record("playing")
        return not self.finished.is_set()

    def position(self):
        self.record("position")
        return 1.5

    def stop(self):
        self.record("stop")

    def close(self):
        self.record("close")


#20261210_kpopmodder: 출력 장치가 없는 환경에서도 구간 반복·중지·소스 교체 계약을 검사한다.
class DesktopAudioTests(unittest.TestCase):
    def test_waveform_preserves_impulses_across_blocks_and_stereo_phase(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "스테레오.wav"
            count = 131072
            data = np.zeros((count, 2), dtype=np.float32)
            data[65535] = [-.75, .75]
            data[65536] = [.5, -.5]
            sf.write(path, data, 32768, subtype="FLOAT")
            cache = WaveformCache()
            wave = cache.read(path)
            self.assertEqual(wave["duration"], 4)
            self.assertEqual(len(wave["peaks"]), 512)
            self.assertEqual(wave["peaks"][255:257], [.75, .5])
            self.assertEqual(sum(wave["peaks"]), 1.25)
            self.assertIs(cache.read(path), wave)
            cache.clear()
            self.assertIsNot(cache.read(path), wave)

    def test_native_owner_loop_pause_source_change_and_close(self):
        devices = []

        def create_device():
            device = RecordingDevice()
            devices.append(device)
            return device

        player = Playback(create_device)
        self.addCleanup(player.close)
        self.assertEqual(player.play("original", 1.2, 2.0, 1.0)["position"], 1.2)
        device, = devices
        self.assertNotEqual(device.owner, get_ident())
        device.finished.set()
        self.assertTrue(player.status()["playing"])
        self.assertIn(("play", 1.0, 2.0), device.calls)
        self.assertEqual(player.stop(), {"playing": False, "position": 1.5, "error": ""})
        self.assertTrue(player.play("after", 1.5, 4)["playing"])
        self.assertIn(("open", "after"), device.calls)
        self.assertIn(("play", 1.5, 3.0), device.calls)
        device.finished.set()
        self.assertEqual(player.status(), {"playing": False, "position": 3.0, "error": ""})
        with self.assertRaises(ValueError):
            player.play("after", float("nan"), 2)
        self.assertTrue(player.play("after", 1, 2)["playing"])
        self.assertFalse(player.reset()["playing"])
        player.close()
        with self.assertRaises(RuntimeError):
            player.status()
