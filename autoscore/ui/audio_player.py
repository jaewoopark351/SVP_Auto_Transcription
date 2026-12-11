#20261210_kpopmodder: Windows 기본 오디오 장치에서 WAV 재생 핸들과 재생 위치를 관리한다.
import ctypes
import uuid
from pathlib import Path


#20261210_kpopmodder: 재생 장치 핸들의 열기·정지·닫기를 한 인스턴스에서 관리한다.
class AudioPlayer:
    """각 창은 자신의 MCI 장치 별칭만 제어하며 자동 판정과 독립적으로 종료한다."""

    def __init__(self):
        self._winmm = ctypes.WinDLL("winmm")
        self._alias = "autoscore" + uuid.uuid4().hex
        self.path = None
        self.duration = 0.0

    def _command(self, command):
        response = ctypes.create_unicode_buffer(256)
        code = self._winmm.mciSendStringW(command, response, len(response), None)
        if code:
            self._winmm.mciGetErrorStringW(code, response, len(response))
            raise OSError(f"오디오 장치 오류 {code} · {response.value}")
        return response.value

    def open(self, path):
        path = Path(path).resolve()
        if self.path == path:
            return
        self.close()
        self._command(f'open "{path}" type waveaudio alias {self._alias}')
        self.path = path
        try:
            self._command(f"set {self._alias} time format milliseconds")
            self.duration = int(self._command(f"status {self._alias} length")) / 1000
        except (ValueError, OSError):
            self.close()
            raise

    def play(self, start, end):
        first = int(max(0, min(self.duration, start)) * 1000)
        last = int(max(0, min(self.duration, end)) * 1000)
        if last <= first:
            raise ValueError("재생 종료 시각이 시작 시각보다 커야 합니다.")
        self._command(f"play {self._alias} from {first} to {last}")

    def stop(self):
        if self.path is not None:
            self._command(f"stop {self._alias}")

    def position(self):
        return int(self._command(f"status {self._alias} position")) / 1000

    def playing(self):
        return self._command(f"status {self._alias} mode").lower() == "playing"

    def close(self):
        if self.path is not None:
            try:
                self._command(f"close {self._alias}")
            finally:
                self.path = None
                self.duration = 0.0
