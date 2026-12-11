#20261210_kpopmodder: 시간상 겹치는 모델 음의 지지 길이와 기존 성부 소속을 대조해 교정한다.
from collections import defaultdict

from .interval_index import IntervalIndex


def _support(note, observations):
    length = note["end"] - note["start"]
    votes = defaultdict(lambda: {"coverage": 0.0, "confidence_area": 0.0, "octave_signal": 0.0,
                                 "onset_distance": float("inf")})
    for obs in observations:
        covered = (min(note["end"], obs["end"]) - max(note["start"], obs["start"])) / length
        vote = votes[obs["pitch"]]
        vote["coverage"] += covered
        vote["confidence_area"] += covered * obs["confidence"]
        vote["onset_distance"] = min(vote["onset_distance"], abs(obs["start"] - note["start"]))
        octaves_up = obs["pitch"] - note["pitch"]
        if octaves_up in (12, 24) and "fundamental_db" in obs:
            lower = obs.get("octave_below_db" if octaves_up == 12 else "two_octaves_below_db")
            upper = obs["fundamental_db"]
            if (lower is not None and upper > -18 and lower < -22 and upper - lower >= 15
                    and obs.get("rms_dbfs", 0) > -58
                    and (octaves_up == 12 or obs.get("octave_below_db", 0) < -20)):
                vote["octave_signal"] += covered
    for vote in votes.values():
        vote["mean_confidence"] = vote["confidence_area"] / vote["coverage"]
    return votes


def decide_pitches(existing, candidates):
    observations = IntervalIndex(candidates)
    originals = IntervalIndex(existing)
    corrections, reviews, decisions = {}, [], []
    for note in existing:
        start, end, pitch = note["start"], note["end"], note["pitch"]
        votes = _support(note, observations.between(start, end))
        original = votes.get(pitch, {})
        # 오래된 SVP의 낮은 음이 약하게 검출돼도 모델이 존재하지 않는 기본파를
        # 착각했을 수 있다. 정렬된 상위 옥타브가 원음에서도 뚜렷하고 모델 역시
        # 이를 지지할 때만 교정을 검토한다. 실제로 두 기본파가 강하면 둘을 보존한다.
        acoustic_octaves = {p for p, v in votes.items()
                            if v["octave_signal"] >= 0.62 and v["mean_confidence"] >= 0.48
                            and v["mean_confidence"] >= original.get("mean_confidence", 0) * 1.20
                            and original.get("mean_confidence", 0) < 0.50}
        status = "KEEP"
        reason = "original_supported"
        recorded = None
        if (original.get("coverage", 0) < 0.40 or original.get("confidence_area", 0) < 0.16
                or acoustic_octaves):
            # 이웃 성부가 이미 부르는 음은 두 성부가 합쳐질 위험이 있어 교정 후보에서 뺀다.
            others = originals.between(start, end)
            plausible = []
            for target, vote in votes.items():
                delta = abs(target - pitch)
                if delta == 0:
                    continue
                occupied = any(other["track"] != note["track"] and other["pitch"] == target
                               and min(end, other["end"]) - max(start, other["start"]) > 0.45 * (end - start)
                               for other in others)
                if occupied:
                    continue
                # 반음은 일부 프레임이 흔들려도 지지될 수 있다. 옥타브와 큰 도약은
                # 길이·어택·강도의 일치를 더 엄격히 요구해 숨은 화음을 기존 음에 덮지 않는다.
                if target in acoustic_octaves:
                    required_coverage, required_confidence = 0.62, 0.48
                elif delta == 1:
                    required_coverage, required_confidence = 0.55, 0.36
                elif delta == 12:
                    required_coverage, required_confidence = 0.74, 0.55
                else:
                    required_coverage, required_confidence = 0.85, 0.67
                if vote["coverage"] < required_coverage or vote["mean_confidence"] < required_confidence:
                    continue
                if vote["onset_distance"] > min(0.17, max(0.065, 0.32 * (end - start))):
                    continue
                rank = vote["confidence_area"] + (0.17 if delta == 1 or target in acoustic_octaves else 0.0)
                if delta not in (1, 12) and target not in acoustic_octaves:
                    # 큰 점프에서는 다른 음이 장시간 함께 들리면 성부를 단정할 수 없다.
                    conflicting = any(p != target and v["confidence_area"] >= 0.22 for p, v in votes.items())
                    if conflicting:
                        continue
                plausible.append((rank, target))
            plausible.sort(reverse=True)
            if (plausible and note.get("editable", True)
                    and (len(plausible) == 1 or plausible[0][0] - plausible[1][0] >= 0.12)):
                recorded = plausible[0][1]
                corrections[note["key"]] = recorded
                reason = "octave_fundamental_support" if recorded in acoustic_octaves else "aligned_pitch_support"
                status = "CORRECT"
            else:
                status = "UNKNOWN"
                reason = ("shared_group" if not note.get("editable", True) else
                          "ambiguous_pitch" if plausible else "insufficient_pitch_evidence")
                reviews.append({"start": start, "end": end, "reason": reason, "note_key": note["key"],
                                "track": note["track"], "pitch": pitch})
        chosen = votes.get(recorded if recorded is not None else pitch, {})
        decisions.append({"key": note["key"], "track": note["track"], "start": start, "end": end,
                          "original_pitch": pitch, "pitch": recorded if recorded is not None else pitch,
                          "action": status, "reason": reason,
                          "coverage": round(chosen.get("coverage", 0), 3),
                          "confidence": round(chosen.get("mean_confidence", 0), 3),
                          "candidates": [{"pitch": p, "coverage": round(v["coverage"], 3),
                                          "confidence": round(v["mean_confidence"], 3),
                                          "octave_signal": round(v["octave_signal"], 3)}
                                         for p, v in sorted(votes.items())]})
    # 한 검출음을 서로 다른 기존 성부의 반음 오류로 동시에 해석하면 교정 직후
    # 같은 음이 두 트랙에서 재생된다. 실제 유니슨의 근거가 부족한 충돌은 원본으로 돌린다.
    proposals = [decision for decision in decisions if decision["action"] == "CORRECT"]
    competing = IntervalIndex(proposals)
    collisions = set()
    for decision in proposals:
        start, end = decision["start"], decision["end"]
        for other in competing.between(start, end):
            if other["key"] == decision["key"] or other["pitch"] != decision["pitch"]:
                continue
            overlap = min(end, other["end"]) - max(start, other["start"])
            if overlap > 0.50 * min(end - start, other["end"] - other["start"]):
                collisions.add(decision["key"])
    for decision in proposals:
        if decision["key"] in collisions:
            del corrections[decision["key"]]
            reviews.append({"start": decision["start"], "end": decision["end"],
                            "reason": "competing_voice", "note_key": decision["key"],
                            "track": decision["track"], "pitch": decision["original_pitch"]})
            decision.update(action="UNKNOWN", reason="competing_voice", pitch=decision["original_pitch"])
    return corrections, reviews, decisions
