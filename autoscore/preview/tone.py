#20261210_kpopmodder: 구간 경계와 상관없이 한 음표의 위상과 음량 봉투를 이어서 렌더한다.
import numpy as np


def add_note(block, block_start, start, end, pitch, sample_rate):
    """절대 샘플 좌표를 사용해 블록에 겹치는 MIDI 음표 부분만 합산한다."""
    left = max(start, block_start)
    right = min(end, block_start + len(block))
    if right <= left:
        return
    age = np.arange(left - start, right - start, dtype=np.float64)
    envelope = np.minimum(1.0, age / (sample_rate * 0.008))
    envelope *= np.minimum(1.0, (end - start - age) / (sample_rate * 0.025))
    frequency = 440.0 * 2.0 ** ((pitch - 69.0) / 12.0)
    phase = age * (2.0 * np.pi * frequency / sample_rate)
    # 원곡에 없는 배음이 검토를 방해하지 않도록 미리 듣기는 기본 주파수로 합성한다.
    block[left - block_start:right - block_start] += (0.34 * envelope * np.sin(phase)).astype(np.float32)
