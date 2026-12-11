#20261210_kpopmodder: 모델의 중복 구간과 새 어택 없는 지속음을 성부 배치 전에 정리한다.
from collections import defaultdict
from math import isfinite


def prepare_candidates(candidates):
    by_pitch = defaultdict(list)
    for raw in candidates:
        note = {key: float(raw[key]) for key in ("start", "end", "confidence")}
        if not all(isfinite(x) for x in note.values()) or note["end"] <= note["start"]:
            raise ValueError("음정 후보의 시간 또는 신뢰도가 유효하지 않습니다.")
        pitch = raw["pitch"]
        if not 0 <= note["confidence"] <= 1 or not 0 <= pitch <= 127 or int(pitch) != pitch:
            raise ValueError("음정 후보의 MIDI 음높이 또는 신뢰도 범위가 잘못되었습니다.")
        note["pitch"] = int(pitch)
        for key in ("onset_strength", "boundary_valley"):
            if key in raw and raw[key] is not None:
                value = float(raw[key])
                if not isfinite(value) or not 0 <= value <= 1:
                    raise ValueError(f"잘못된 모델 경계 근거: {key}")
                note[key] = value
        for key in ("fundamental_db", "octave_below_db", "two_octaves_below_db", "rms_dbfs"):
            if key in raw and raw[key] is not None:
                value = float(raw[key])
                if not isfinite(value):
                    raise ValueError(f"잘못된 주파수 강도: {key}")
                note[key] = value
        by_pitch[note["pitch"]].append(note)

    prepared = []
    duplicates = 0
    sustains = 0
    for notes in by_pitch.values():
        voice = []
        for note in sorted(notes, key=lambda n: (n["start"], n["end"])):
            if voice:
                previous = voice[-1]
                gap = note["start"] - previous["end"]
                shortest = min(previous["end"] - previous["start"], note["end"] - note["start"])
                duplicate = -gap >= 0.70 * shortest
                # 프레임 사이 작은 틈만으로 같은 음을 합치면 재발음이 사라진다.
                # 두 구간 사이 활성도가 계속 유지되고 새 어택이 약할 때만 붙인다.
                onset = note.get("onset_strength", 1.0)
                valley = note.get("boundary_valley", 0.0)
                # 모델의 onset은 주변 성부의 새 발음에도 반응한다. 이전 실제 어택보다
                # 훨씬 약하고 음높이 활성도가 경계에서 유지될 때만 분할을 되돌린다.
                weaker_than_attack = (valley >= 0.84 and onset <= 0.63
                                      and onset <= previous.get("onset_strength", 0) * 0.70)
                sustained = (-0.025 <= gap <= 0.035 and valley >= 0.72
                             and (onset < 0.42 or weaker_than_attack))
                if duplicate or sustained:
                    previous["end"] = max(previous["end"], note["end"])
                    previous["confidence"] = max(previous["confidence"], note["confidence"])
                    duplicates += int(duplicate)
                    sustains += int(not duplicate)
                    continue
                if gap < 0:
                    # 같은 음의 분명한 재발음은 새 어택 위치에서 앞 음을 끝낸다.
                    previous["end"] = note["start"]
            voice.append(note)
        prepared.extend(voice)
    prepared.sort(key=lambda n: (n["start"], n["pitch"], n["end"]))
    levels = sorted(note["rms_dbfs"] for note in prepared if "rms_dbfs" in note)
    # 반주 제거 잔류음에서도 ONNX가 높은 음표 확률을 낼 수 있다. 곡의 강한
    # 후보에 비해 44 dB 이상 감쇠된 구간을 기록하므로 조용하게 녹음한 곡 전체에
    # 고정 음량 문턱을 적용하지 않는다. 이미 입력된 음표는 여기서 삭제하지 않는다.
    reference = levels[int(0.9 * (len(levels) - 1))] if levels else None
    accepted = []
    quiet = 0
    for index, note in enumerate(prepared):
        note["candidate_id"] = index
        if reference is not None and note.get("rms_dbfs", reference) < reference - 44:
            quiet += 1
            continue
        accepted.append(note)
    return accepted, duplicates, sustains, quiet
