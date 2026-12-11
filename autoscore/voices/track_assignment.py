#20261210_kpopmodder: 같은 시점에 시작하는 여러 음을 트랙별 문맥에 맞춰 공동 배정한다.
from bisect import bisect_left, insort
from itertools import count

import numpy as np
from scipy.optimize import linear_sum_assignment


def _prediction(context, gap, future=False):
    anchor = context[0]
    if len(context) < 2 or gap > 0.60:
        return anchor[2]
    neighbor = context[1]
    internal_gap = neighbor[0] - anchor[1] if future else anchor[0] - neighbor[1]
    if internal_gap > 0.45:
        return anchor[2]
    # 양쪽 선율이 교차할 때 직전 음과의 거리만 쓰면 성부가 바뀐다. 가까운 두 음에서
    # 진행 방향을 구하되 넓은 도약을 계속 외삽하지 않도록 예상 이동량을 제한한다.
    motion = max(-4.0, min(4.0, anchor[2] - neighbor[2]))
    return anchor[2] + motion


def _placement(timeline, note):
    start, end, pitch = note["start"], note["end"], note["pitch"]
    slot = bisect_left(timeline, (start,))
    # 사용자가 이미 겹쳐 놓은 원본 음표까지 확인한다. 긴 음은 이전 시작 시각보다
    # 먼저 시작할 수 있어 바로 옆 음표 하나로 공백을 단정할 수 없다.
    prior = timeline[:slot]
    previous_end = max((old[1] for old in prior), default=start)
    next_start = timeline[slot][0] if slot < len(timeline) else end
    left, right = max(start, previous_end), min(end, next_start)
    clipped = left - start + end - right
    if right - left < 0.055 or clipped > min(0.055, (end - start) * 0.23):
        return None
    history = list(reversed(prior[-2:]))
    ahead = timeline[slot:slot+2]
    weighted_cost, weights = 0.0, 0.0
    nearest = float("inf")
    for context, gap, future in ((history, left - previous_end, False),
                                 (ahead, next_start - right, True)):
        if not context:
            continue
        nearest = min(nearest, gap)
        # 멀리 떨어진 성부 앵커는 현재 프레이즈의 연속성보다 영향이 작다.
        weight = (0.80 if future else 1.0) / (0.18 + gap)
        projected = _prediction(context, gap, future)
        error = 0.74 * abs(projected - pitch) + 0.26 * abs(context[0][2] - pitch)
        weighted_cost += weight * min(error, 18)
        weights += weight
    cost = weighted_cost / weights if weights else 6.0
    cost += min(3.5, nearest * 1.8) + clipped * 28
    return min(cost, 21.0), left, right, nearest


def assign_tracks(existing, pending, track_count):
    timelines = {}
    for note in existing:
        timelines.setdefault(note["track"], []).append((note["start"], note["end"], note["pitch"]))
    for timeline in timelines.values():
        timeline.sort()
    ordered = sorted(pending, key=lambda n: (n["start"], n["pitch"]))
    serial = count(track_count)
    additions, decisions, reviews = [], [], []
    pos = 0
    while pos < len(ordered):
        end = pos + 1
        while end < len(ordered) and ordered[end]["start"] - ordered[pos]["start"] <= 0.035:
            end += 1
        chord = ordered[pos:end]
        track_ids = sorted(timelines)
        slots = [[_placement(timelines[tid], note) for tid in track_ids] for note in chord]
        # 새 트랙은 실제로 기존 트랙에 자리가 없는 경우에만 연다. 음높이순으로
        # 슬롯을 고정하지 않고 한 화음 전체의 문맥 비용 합을 최소화한다.
        costs = np.full((len(chord), len(track_ids) + len(chord)), 23.0)
        for row, choices in enumerate(slots):
            for col, placement in enumerate(choices):
                costs[row, col] = placement[0] if placement else 1e6
        row_ids, col_ids = linear_sum_assignment(costs)
        optimal = costs[row_ids, col_ids].sum()
        for row, col in zip(row_ids, col_ids):
            note = chord[row]
            # 이미 가까운 시각에 울리던 두 성부가 거의 같은 비용으로 연결된다면
            # 임의의 트랙 번호가 음의 소속을 결정하지 않도록 차선 전체 배치를 대조한다.
            if col < len(track_ids) and slots[row][col][3] < 0.32:
                local = [i for i, place in enumerate(slots[row]) if i != col and place
                         and place[3] < 0.32 and abs(place[0] - costs[row, col]) < 1.0]
                if local:
                    alternative = costs.copy()
                    alternative[row, :] = 1e6
                    alternative[row, local] = costs[row, local]
                    rows2, cols2 = linear_sum_assignment(alternative)
                    margin = float(alternative[rows2, cols2].sum() - optimal)
                    if margin < 0.35:
                        reviews.append({"start": note["start"], "end": note["end"],
                                        "reason": "ambiguous_voice", "pitch": note["pitch"],
                                        "track_options": [track_ids[col], *(track_ids[i] for i in local)],
                                        "assignment_margin": round(margin, 3)})
                        continue
            if col >= len(track_ids):
                tid, left, right = next(serial), note["start"], note["end"]
                timelines[tid] = []
                assignment = "new_voice"
            else:
                tid = track_ids[col]
                _, left, right, _ = slots[row][col]
                assignment = "continue_voice"
            insort(timelines[tid], (left, right, note["pitch"]))
            additions.append({"track": tid, "start": left, "end": right, "pitch": note["pitch"]})
            decisions.append({"candidate_id": note["candidate_id"], "track": tid, "pitch": note["pitch"],
                              "start": left, "end": right, "reason": assignment,
                              "continuity_cost": round(float(costs[row, col]), 3),
                              "confidence": round(note["confidence"], 3)})
        pos = end
    return additions, decisions, reviews
