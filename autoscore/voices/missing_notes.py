#20261210_kpopmodder: 기존 음으로 설명되지 않은 후보에서 배음과 경계 오차를 제거한다.
from collections import Counter

from .interval_index import IntervalIndex


def _uncovered(start, end, matches):
    cursor = start
    intervals = []
    for note in matches:
        if note["start"] > cursor:
            intervals.append((cursor, min(end, note["start"])))
        cursor = max(cursor, note["end"])
    if cursor < end:
        intervals.append((cursor, end))
    return intervals


def _likely_overtone(note, neighbors):
    duration = note["end"] - note["start"]
    for low in neighbors:
        if note["pitch"] - low["pitch"] not in (12, 19, 24, 28, 31):
            continue
        intersection = min(note["end"], low["end"]) - max(note["start"], low["start"])
        locked_onset = abs(note["start"] - low["start"]) < 0.06
        if (intersection >= 0.85 * duration and locked_onset
                and note["confidence"] < 0.58 * low["confidence"]):
            return True
    return False


def missing_candidates(resolved, candidates, pitch_reviews):
    fixed = IntervalIndex(resolved)
    observed = IntervalIndex(candidates)
    uncertain = IntervalIndex(pitch_reviews)
    pending, reviews, counts = [], [], Counter()
    for note in candidates:
        start, end, pitch = note["start"], note["end"], note["pitch"]
        intervals = fixed.between(start, end)
        # 교정 전 잘못된 음을 저신뢰 후보로 다시 추가하면 이미 해결한 오류가
        # 다른 트랙에서 재생된다. 해당 원본 음표가 차지한 구간에서만 중복을 막는다.
        matches = [old for old in intervals if pitch in (old["pitch"], old["source_pitch"])]
        pieces = _uncovered(start, end, matches)
        if not pieces:
            counts["covered_by_score"] += 1
            continue
        if not matches and _likely_overtone(note, observed.between(start, end)):
            counts["likely_overtone"] += 1
            continue
        for left, right in pieces:
            duration = right - left
            if duration < (0.115 if matches else 0.065):
                counts["boundary_or_short"] += 1
                continue
            neighbors = uncertain.between(left, right)
            unresolved = any(abs(old["pitch"] - pitch) in (1, 12)
                             and min(right, old["end"]) - max(left, old["start"]) > 0.60 * duration
                             for old in neighbors)
            if unresolved:
                counts["unresolved_original"] += 1
                continue
            # 긴 꼬리도 원음에서 충분히 검출된 경우만 새 음표로 기록한다. 이로써
            # 기존 음표의 길이와 발음은 보존하면서 이후 성부를 같은 트랙에 연결할 수 있다.
            required_confidence = 0.35 if duration >= 0.16 else 0.47
            if note["confidence"] < required_confidence:
                counts["weak_candidate"] += 1
                reviews.append({"start": left, "end": right, "reason": "weak_candidate",
                                "pitch": pitch, "confidence": note["confidence"]})
                continue
            pending.append({**note, "start": left, "end": right})
    return pending, reviews, dict(counts)
