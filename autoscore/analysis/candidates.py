#20261210_kpopmodder: 공식 음표 변환기에 나온 후보에 재발음·지속음 판정용 경계 근거를 붙인다.
import numpy as np


def decode(frames, onsets, times, duration):
    from basic_pitch.note_creation import MIDI_OFFSET, output_to_notes_polyphonic

    # 모델의 마지막 음에도 종료 경계가 생기도록 길이가 정해진 무음 꼬리를 붙인다.
    # 무음 입력에서는 공식 onset 추정의 0으로 나누기를 피한다.
    if not np.any(frames > 0.20):
        return []
    pad = ((0, 14), (0, 0))
    events = output_to_notes_polyphonic(
        np.pad(frames, pad), np.pad(onsets, pad), onset_thresh=0.5, frame_thresh=0.28,
        min_note_len=7, infer_onsets=True, melodia_trick=True, min_freq=None, max_freq=None,
    )
    result = []
    for first, last, pitch, strength in events:
        if first >= len(times):
            continue
        start = float(times[first])
        end = float(times[last]) if last < len(times) else float(duration)
        if end <= start:
            continue
        column = int(pitch) - MIDI_OFFSET
        boundary = frames[max(0, first - 3):first + 3, column]
        shoulder = frames[max(0, first - 5):first + 6, column]
        onset_strength = float(onsets[max(0, first - 1):first + 2, column].max())
        result.append(dict(start=start, end=end, pitch=int(pitch), confidence=float(strength),
                           onset_strength=onset_strength,
                           boundary_valley=float(boundary.min() / max(float(shoulder.max()), 1e-6))))
    return sorted(result, key=lambda note: (note["start"], note["pitch"]))
