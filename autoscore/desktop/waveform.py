#20261210_kpopmodder: 실제 음원의 구간별 피크만 WebView로 보내며 원음은 로컬 디스크에 둔다.
from collections import OrderedDict
from pathlib import Path
from threading import Lock

import numpy as np
import soundfile as sf


def read_waveform(path, columns=512):
    with sf.SoundFile(path) as audio:
        count = len(audio)
        if count <= 0 or audio.samplerate <= 0:
            raise ValueError("파형을 표시할 오디오 샘플이 없습니다.")
        columns = min(columns, count)
        peaks = np.zeros(columns, dtype=np.float32)
        offset = 0
        for block in audio.blocks(blocksize=65536, dtype="float32", always_2d=True):
            # 좌우 채널을 더하면 역상 신호가 지워진다. 채널별 절댓값의 최댓값을 사용한다.
            amplitudes = np.max(np.abs(block), axis=1)
            if not np.isfinite(amplitudes).all():
                raise ValueError("음원 파형에 유효하지 않은 샘플이 있습니다.")
            indices = np.arange(offset, offset + len(block), dtype=np.int64) * columns // count
            # 각 열에 속하는 연속 샘플들만 함께 축약하고 청크 경계에서는 최대 피크를 유지한다.
            boundaries = np.r_[0, np.flatnonzero(np.diff(indices)) + 1]
            buckets = indices[boundaries]
            peaks[buckets] = np.maximum(peaks[buckets], np.maximum.reduceat(amplitudes, boundaries))
            offset += len(block)
        return {"duration": count / audio.samplerate, "peaks": np.minimum(peaks, 1.0).tolist()}


#20261210_kpopmodder: 현재 창에서 비교 중인 원곡·트랙의 작은 파형 요약만 캐싱한다.
class WaveformCache:
    def __init__(self):
        self._items = OrderedDict()
        self._lock = Lock()
        self._generation = 0

    def read(self, path):
        target = Path(path).resolve(strict=True)
        stat = target.stat()
        key = (target, stat.st_size, stat.st_mtime_ns)
        with self._lock:
            generation = self._generation
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]
        waveform = read_waveform(target)
        with self._lock:
            if generation == self._generation:
                self._items[key] = waveform
                if len(self._items) > 12:
                    self._items.popitem(last=False)
        return waveform

    def clear(self):
        with self._lock:
            self._generation += 1
            self._items.clear()
