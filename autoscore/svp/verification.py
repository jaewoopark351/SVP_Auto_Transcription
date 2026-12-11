#20261210_kpopmodder: 저장된 파일에서 실제 추가 음표를 식별한 뒤 모든 원본 필드를 일대일 대조한다.
from collections import Counter, defaultdict
from copy import deepcopy
import json
import logging

from .new_elements import existing_ids
from .references import locate, placements
from .score import score_notes
from .tempo_map import TempoMap


def _groups(doc):
    yield from doc.get("library", [])
    for track in doc["tracks"]:
        if "mainGroup" in track:
            yield track["mainGroup"]


def _check_overlaps(occupancy):
    for intervals in occupancy.values():
        last_end = None
        last_new_end = None
        for begin, end, new in sorted(intervals):
            conflict_end = last_end if new else last_new_end
            if conflict_end is not None and begin < conflict_end:
                raise ValueError("신규 음표가 같은 트랙의 다른 음표와 겹칩니다.")
            last_end = end if last_end is None else max(last_end, end)
            if new:
                last_new_end = end if last_new_end is None else max(last_new_end, end)


def validate(original, newdoc, corrections, additions):
    old_ids = existing_ids(original)
    old_tracks = len(original["tracks"])
    before, recovered = deepcopy(original), deepcopy(newdoc)
    if len(recovered["tracks"]) < old_tracks:
        raise ValueError("기존 트랙이 사라졌습니다.")
    expected_count = len({n["track"] for n in additions if n["track"] >= old_tracks})
    if len(recovered["tracks"]) - old_tracks != expected_count:
        raise ValueError("신규 트랙 수가 요청과 다릅니다.")
    allocated = set()
    for track in recovered["tracks"][old_tracks:]:
        if track.get("groups") or track["mainRef"].get("groupID") != track["mainGroup"].get("uuid"):
            raise ValueError("신규 트랙 그룹 참조가 올바르지 않습니다.")
        tags = [track["mainGroup"].get("uuid"), track["mainRef"].get("uuid")]
        if "uuid" in track:
            tags.append(track["uuid"])
        for tag in tags:
            if not isinstance(tag, str) or not tag or tag in old_ids or tag in allocated:
                raise ValueError("신규 트랙 또는 그룹의 식별자가 충돌합니다.")
            allocated.add(tag)
    clock = TempoMap(original)
    expected = Counter((a["track"], clock.to_blick(a["start"]), clock.to_blick(a["end"]), a["pitch"])
                       for a in additions)
    observed = Counter()
    occupancy = defaultdict(list)
    for old in score_notes(original):
        occupancy[old["track"]].append((clock.to_blick(old["start"]), clock.to_blick(old["end"]), False))
    seen_new = set()
    unique_placements = {item.path: item for item in placements(recovered)}
    for place in unique_placements.values():
        if "notes" not in place.group:
            continue
        retained = []
        for note in place.group["notes"]:
            tag = note.get("uuid")
            if tag is None or tag in old_ids:
                retained.append(note)
                continue
            if not isinstance(tag, str) or not tag or tag in allocated or tag in seen_new:
                raise ValueError("신규 음표 식별자가 충돌합니다.")
            if note.get("lyrics") != "la" or note["duration"] <= 0 or place.shared or not place.visible:
                raise ValueError("신규 음표의 가사·길이·그룹 배치가 유효하지 않습니다.")
            begin = note["onset"] + place.offset
            end = begin + note["duration"]
            if place.bounds(begin, end) != (begin, end):
                raise ValueError("신규 음표가 그룹 재생 범위를 벗어납니다.")
            observed[(place.track, begin, end, note["pitch"] + place.transpose)] += 1
            occupancy[place.track].append((begin, end, True))
            seen_new.add(tag)
        place.group["notes"] = retained
        if not retained and place.track < old_tracks and "notes" not in locate(original, place.path):
            del place.group["notes"]
    if observed != expected or len(seen_new) != len(additions):
        raise ValueError("요청된 신규 음표와 결과의 트랙·시간·음높이가 다릅니다.")
    _check_overlaps(occupancy)
    # 새 트랙에 기존 음표의 복제본이 들어있어도 검출한다.
    if any(t["mainGroup"].get("notes") for t in recovered["tracks"][old_tracks:]):
        raise ValueError("신규 트랙에 예정되지 않은 음표가 있습니다.")
    del recovered["tracks"][old_tracks:]
    editable = {r["key"] for r in score_notes(original) if r["editable"]}
    if not set(corrections).issubset(editable):
        raise ValueError("보호 대상 음표에 교정이 요청되었습니다.")
    for place in placements(before):
        for index, note in enumerate(place.group.get("notes", [])):
            key = place.key(index)
            if key in corrections:
                note["pitch"] = corrections[key] - place.transpose

    #20261210_kpopmodder: 재생 목록에서 제외되는 음표와 미해석 필드를 포함해
    # 문서 전체를 비교한다. JSON 표현 비교는 False와 0의 타입 변경도 구별한다.
    canonical = dict(ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    if json.dumps(before, **canonical) != json.dumps(recovered, **canonical):
        raise ValueError("기존 음표·그룹·트랙·프로젝트에 허용 범위 밖 변경이 있습니다.")
    physical_notes = sum(len(g.get("notes", [])) for g in _groups(original))
    by_track = defaultdict(int)
    for row in score_notes(newdoc):
        by_track[str(row["track"])] += 1
    report = dict(status="PASS", original_notes_checked=physical_notes, protected_field_differences=0,
                  lyrics_preserved=physical_notes, phonemes_preserved=physical_notes, corrected_notes=len(corrections),
                  added_notes=len(seen_new), added_tracks=expected_count, notes_by_track=dict(by_track))
    logging.getLogger(__name__).info("svp_validation %s", report)
    return report
