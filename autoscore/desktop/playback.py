#20261210_kpopmodder: WebView 호출마다 달라지는 스레드와 Windows MCI 장치 소유 스레드를 분리한다.
import logging
import math
from concurrent.futures import Future
from queue import Queue, Empty
from threading import Lock, Thread

from autoscore.ui.audio_player import AudioPlayer
from .waveform import WaveformCache


#20261210_kpopmodder: 한 창의 재생·정지·반복·해제를 하나의 장치 스레드에서 순서대로 처리한다.
class Playback:
    def __init__(self, player_factory=AudioPlayer):
        self._factory = player_factory
        self._waves = WaveformCache()
        self._queue = Queue()
        self._lock = Lock()
        self._closed = False
        self._device = None
        self._playing = False
        self._position = 0.0
        self._end = 0.0
        self._repeat_from = None
        self._error = ""
        self._thread = Thread(target=self._listen, name="autoscore-audio", daemon=True)
        self._thread.start()

    def wave(self, path):
        return self._waves.read(path)

    def _submit(self, command, *args):
        with self._lock:
            if self._closed:
                if command == "close":
                    return None
                raise RuntimeError("미리 듣기 창이 닫혔습니다.")
            if command == "close":
                self._closed = True
            reply = Future()
            self._queue.put((command, args, reply))
        return reply.result()

    def play(self, path, start, end, loop_start=None):
        return self._submit("play", path, start, end, loop_start)

    def stop(self):
        return self._submit("stop")

    def status(self):
        return self._submit("status")

    def reset(self):
        self._waves.clear()
        return self._submit("reset")

    def close(self):
        self._waves.clear()
        self._submit("close")
        self._thread.join()

    def _update_position(self):
        if not self._playing:
            return
        if self._device.playing():
            self._position = min(self._end, self._device.position())
        elif self._repeat_from is not None:
            self._device.play(self._repeat_from, self._end)
            self._position = self._repeat_from
        else:
            self._position = self._end
            self._playing = False

    def _start(self, path, start, end, loop_start):
        values = [start, end] if loop_start is None else [start, end, loop_start]
        if not all(type(value) in (int, float) and math.isfinite(value) for value in values):
            raise ValueError("유효한 재생 시간을 입력하세요.")
        if self._device is None:
            self._device = self._factory()
        self._device.open(path)
        end = min(float(end), self._device.duration)
        if not 0 <= start < end or (loop_start is not None and not 0 <= loop_start <= start):
            raise ValueError("재생 시작·끝과 반복 구간을 확인하세요.")
        self._device.play(start, end)
        self._position, self._end, self._repeat_from = start, end, loop_start
        self._error = ""
        self._playing = True

    def _dispatch(self, command, args):
        if command == "play":
            self._start(*args)
        elif command == "status":
            self._update_position()
        elif command == "stop":
            if self._playing:
                self._position = self._device.position()
                self._device.stop()
            self._playing = False
        elif command in ("close", "reset"):
            self._playing = False
            if self._device:
                self._device.close()
            self._position = 0.0
            self._error = ""
        return {"position": self._position, "playing": self._playing, "error": self._error}

    def _listen(self):
        while True:
            try:
                command, args, reply = self._queue.get(timeout=0.025 if self._playing else None)
            except Empty:
                try:
                    self._update_position()
                except (OSError, ValueError) as exc:
                    self._playing, self._error = False, str(exc)
                    logging.getLogger(__name__).warning("preview_device_failed: %s", exc)
                continue
            try:
                reply.set_result(self._dispatch(command, args))
            except Exception as exc:
                # Future로 호출자에게 장치·입력 오류를 전달하고 다음 정상 소스 선택을 허용한다.
                self._playing, self._error = False, str(exc)
                if self._device:
                    try:
                        self._device.close()
                    except OSError:
                        logging.getLogger(__name__).warning("preview_device_close_failed")
                reply.set_exception(exc)
            if command == "close":
                return
