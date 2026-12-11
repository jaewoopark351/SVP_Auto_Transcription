#20261210_kpopmodder: 그룹의 실제 저장 위치와 여러 트랙에서 공유하는 참조를 해석한다.
from collections import Counter

from .placement import Placement


def locate(document, path):
    current = document
    for field in path:
        current = current[field]
    return current


def is_audio(ref):
    return bool(ref.get("isInstrumental") or "audio" in ref)


def placements(document):
    library = {}
    for index, group in enumerate(document.get("library", [])):
        group_id = group["uuid"]
        if group_id in library:
            raise ValueError(f"중복된 SVP 그룹 식별자: {group_id}")
        library[group_id] = ("library", index)
    result = []
    for track_number, track in enumerate(document["tracks"]):
        mixer = track.get("mixer", {})
        main_ref = track.get("mainRef", {})
        refs = [("main", main_ref)] + [(str(i), ref) for i, ref in enumerate(track.get("groups", []))]
        for slot, ref in refs:
            if is_audio(ref):
                continue
            if slot == "main" and "mainGroup" in track:
                path = ("tracks", track_number, "mainGroup")
                uid = track["mainGroup"].get("uuid")
                if ref.get("groupID", uid) != uid:
                    raise ValueError("트랙 주 그룹과 참조 식별자가 일치하지 않습니다.")
            elif slot == "main" and not ref:
                continue
            else:
                path = library.get(ref.get("groupID"))
                if path is None:
                    raise ValueError(f"찾을 수 없는 SVP 그룹 참조: {ref.get('groupID')}")
            group = locate(document, path)
            if not isinstance(group.get("notes", []), list):
                raise ValueError("음표 그룹의 notes 배열이 유효하지 않습니다.")
            for field in ("blickOffset", "pitchOffset", "blickAbsoluteBegin", "blickAbsoluteEnd"):
                if type(ref.get(field, 0)) is not int:
                    raise ValueError(f"지원하지 않는 그룹 오프셋: {field}")
            visible = not (ref.get("mute") or mixer.get("mute"))
            result.append(Placement(track_number, slot, path, group, ref, visible))
    uses = Counter(item.path for item in result)
    for item in result:
        item.shared = uses[item.path] > 1
    return result
