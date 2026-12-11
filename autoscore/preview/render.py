#20261210_kpopmodder: 동일한 원음 시간축에서 수정 전후와 성부별 비교 WAV를 생성한다.
import math
import wave
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from .tone import add_note


def _score_samples(notes, offset, rate):
    tracks = defaultdict(list)
    for note in notes:
        start = round((note["start"] - offset) * rate)
        end = round((note["end"] - offset) * rate)
        if end > start and end > 0:
            tracks[int(note["track"])].append((start, end, float(note["pitch"])))
    return {index: sorted(spans) for index, spans in tracks.items()}


def _blocks(spans, frames, rate):
    # 겹치지 않는 먼 과거와 미래 음표를 매 블록마다 전곡 탐색하지 않는다.
    index = 0
    active = []
    for base in range(0, frames, rate):
        length = min(rate, frames - base)
        active = [note for note in active if note[1] > base]
        while index < len(spans) and spans[index][0] < base + length:
            active.append(spans[index])
            index += 1
        audio = np.zeros(length, dtype=np.float32)
        for start, end, pitch in active:
            add_note(audio, base, start, end, pitch, rate)
        yield audio


def _open_wave(stack, path, rate):
    sink = stack.enter_context(path.open("xb"))
    writer = stack.enter_context(wave.open(sink, "wb"))
    writer.setparams((1, 2, rate, 0, "NONE", "not compressed"))
    return writer


def _write_pcm(writer, samples):
    # 동일한 선형 음량을 사용하고 다수의 동시음만 소프트 리미터로 눌러 넘침을 방지한다.
    writer.writeframesraw(np.rint(np.tanh(samples) * 32767.0).astype("<i2").tobytes())


def render_previews(out_dir, before_notes, after_notes, duration, audio_offset=0.0, *, cancelled=lambda: False):
    """원곡과 같은 길이의 모노 PCM 파일을 만들고 GUI 표시명과 절대경로를 반환한다."""
    if not math.isfinite(duration) or duration <= 0 or not math.isfinite(audio_offset):
        raise ValueError("미리 듣기 시간 범위가 유효하지 않습니다.")
    directory = Path(out_dir).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    rate = 24000
    frames = max(1, round(duration * rate))
    before = _score_samples(before_notes, audio_offset, rate)
    after = _score_samples(after_notes, audio_offset, rate)
    old_notes = sorted(note for track in before.values() for note in track)
    old_blocks = _blocks(old_notes, frames, rate)
    paths = {"수정 전 · 전체 음표": directory / "before.wav", "수정 후 · 전체 음표": directory / "after.wav"}
    track_paths = {index: directory / f"track-{index + 1:02}.wav" for index in sorted(after)}
    for index, path in track_paths.items():
        paths[f"수정 후 · 트랙 {index + 1}"] = path

    with ExitStack() as stack:
        old_writer = _open_wave(stack, paths["수정 전 · 전체 음표"], rate)
        new_writer = _open_wave(stack, paths["수정 후 · 전체 음표"], rate)
        stems = [(_open_wave(stack, path, rate), _blocks(after[index], frames, rate))
                 for index, path in track_paths.items()]
        for old in old_blocks:
            if cancelled():
                raise InterruptedError("미리 듣기 생성을 취소했습니다.")
            _write_pcm(old_writer, old)
            mixed = np.zeros_like(old)
            for writer, blocks in stems:
                track = next(blocks)
                mixed += track
                _write_pcm(writer, track)
            _write_pcm(new_writer, mixed)
    return {label: str(path) for label, path in paths.items()}
