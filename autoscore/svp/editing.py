#20261210_kpopmodder: 기존 데이터의 깊은 복사본에 승인된 음높이와 누락 음표만 반영한다.
from collections import defaultdict
from copy import deepcopy
import logging

from .new_elements import existing_ids, new_note, new_track
from .references import placements
from .score import score_notes
from .tempo_map import TempoMap


def _writable(place, begin, end):
    return (place.visible and not place.shared and begin >= place.offset
            and place.bounds(begin, end) == (begin, end))


def _pitch(value):
    if type(value) is not int or not 0 <= value <= 127:
        raise ValueError(f"MIDI 음높이 범위를 벗어났습니다: {value}")
    return value


def render(doc, corrections, additions):
    updated = deepcopy(doc)
    clock = TempoMap(doc)
    used = existing_ids(doc)
    visible = {n["key"]: n for n in score_notes(doc)}
    owners = placements(updated)
    targets = {place.key(i): (place, note) for place in owners
               for i, note in enumerate(place.group.get("notes", []))}
    for key, sounding_pitch in corrections.items():
        if key not in visible or not visible[key]["editable"]:
            raise ValueError(f"독립적으로 교정할 수 없는 기존 음표입니다: {key}")
        place, note = targets[key]
        note["pitch"] = _pitch(_pitch(sounding_pitch) - place.transpose)
    additions_by_track = defaultdict(list)
    for addition in additions:
        number = addition["track"]
        if type(number) is not int or number < 0:
            raise ValueError(f"추가할 트랙 번호가 유효하지 않습니다: {number}")
        additions_by_track[number].append(addition)
    #20261210_kpopmodder: 빈 중간 트랙을 암묵적으로 만들지 않으며 새 그룹이나
    # 다른 자원의 편집을 피하기 위해 새 트랙 번호는 이어서 부여한다.
    for number in sorted(additions_by_track):
        if number >= len(updated["tracks"]):
            if number != len(updated["tracks"]):
                raise ValueError("새 트랙 번호는 기존 트랙 뒤에 연속으로 배치해야 합니다.")
            updated["tracks"].append(new_track(updated, number, used))
    by_track = defaultdict(list)
    for place in placements(updated):
        by_track[place.track].append(place)

    for number, additions_here in additions_by_track.items():
        destinations = defaultdict(list)
        groups = {}
        for addition in additions_here:
            begin, end = clock.to_blick(addition["start"]), clock.to_blick(addition["end"])
            if end <= begin:
                raise ValueError("신규 음표의 길이는 0보다 커야 합니다.")
            options = [item for item in by_track[number] if _writable(item, begin, end)]
            if not options:
                raise ValueError(f"트랙 {number}에 이 구간을 기록할 독립 보컬 그룹이 없습니다.")
            # 기존 보컬 그룹 범위 안에서는 그 그룹의 발음/가수 설정을 이어받는다.
            # 같은 구간에 여러 그룹이 있으면 독립적인 mainGroup을 우선한다.
            clips = [p for p in options if p.slot != "main"]
            choice = clips[0] if len(clips) == 1 else next((p for p in options if p.slot == "main"), options[0])
            note = new_note(begin - choice.offset, end - begin,
                            _pitch(_pitch(addition["pitch"]) - choice.transpose), used)
            destinations[choice.path].append(note)
            groups[choice.path] = choice.group
        for path, added_notes in destinations.items():
            group = groups[path]
            old_notes = group.get("notes", [])
            if any(a["onset"] > b["onset"] for a, b in zip(old_notes, old_notes[1:])):
                raise ValueError("정렬되지 않은 원본 그룹의 음표 순서를 변경할 수 없습니다.")
            group["notes"] = sorted([*old_notes, *added_notes], key=lambda n: n["onset"])
    logging.getLogger(__name__).info("svp_render corrections=%d additions=%d new_tracks=%d",
                                     len(corrections), len(additions), len(updated["tracks"]) - len(doc["tracks"]))
    return updated
