#20261210_kpopmodder: 외부 채보에 제공할 음표 시각·음높이와 수정 가능 여부를 읽는다.
from .references import placements
from .tempo_map import TempoMap


def score_notes(doc):
    clock = TempoMap(doc)
    rows = []
    for place in placements(doc):
        if not place.visible:
            continue
        for i, note in enumerate(place.group.get("notes", [])):
            if note.get("attributes", {}).get("muted") or note.get("musicalType", "singing") != "singing":
                continue
            if any(type(note.get(f)) is not int for f in ("onset", "duration", "pitch")) or note["duration"] <= 0:
                raise ValueError("음표의 시작·길이·음높이가 유효하지 않습니다.")
            begin = note["onset"] + place.offset
            end = begin + note["duration"]
            left, right = place.bounds(begin, end)
            if left >= right:
                continue
            rows.append(dict(key=place.key(i), track=place.track, start=clock.to_seconds(left),
                             end=clock.to_seconds(right), pitch=note["pitch"] + place.transpose,
                             editable=not place.shared and (begin, end) == (left, right)))
    return sorted(rows, key=lambda n: (n["start"], n["track"], n["end"]))
