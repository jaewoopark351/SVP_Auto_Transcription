#20261210_kpopmodder: 새 SVP 요소의 고유 식별자와 독립적인 기본 설정만 생성한다.
from copy import deepcopy
from uuid import uuid4


def existing_ids(node):
    result = set()
    if isinstance(node, dict):
        if isinstance(node.get("uuid"), str):
            result.add(node["uuid"])
        for value in node.values():
            if isinstance(value, (dict, list)):
                result.update(existing_ids(value))
    elif isinstance(node, list):
        for value in node:
            if isinstance(value, (dict, list)):
                result.update(existing_ids(value))
    return result


def fresh_id(used, short=False):
    while True:
        value = uuid4().hex[:16] if short else str(uuid4())
        if value not in used:
            used.add(value)
            return value


def new_track(document, number, used):
    template = next((t for t in document["tracks"] if not t.get("mainRef", {}).get("isInstrumental")
                     and "audio" not in t.get("mainRef", {})), {})
    group_id = fresh_id(used)
    group = dict(name="main", uuid=group_id, notes=[], parameters={}, pitchControls=[], vocalModes={})
    template_group = template.get("mainGroup", {})
    if "musicalScale" in template_group:
        group["musicalScale"] = deepcopy(template_group["musicalScale"])
    template_ref = template.get("mainRef", {})
    ref = {key: deepcopy(template_ref[key]) for key in ("database", "dictionary", "voice", "voicePresetName")
           if key in template_ref}
    ref.update(uuid=fresh_id(used), groupID=group_id, blickAbsoluteBegin=0, blickAbsoluteEnd=-1,
               blickOffset=0, pitchOffset=0, mute=False, isInstrumental=False)
    track = dict(name=f"자동 채보 {number + 1}", dispOrder=number, dispColor="ff4794cb",
                 renderEnabled=True, mainGroup=group, mainRef=ref, groups=[],
                 mixer=dict(gainDecibel=0.0, pan=0.0, mute=False, solo=False, display=True))
    if "uuid" in template:
        track["uuid"] = fresh_id(used)
    return track


def new_note(onset, duration, pitch, used):
    return dict(uuid=fresh_id(used, short=True), musicalType="singing", lyrics="la", phonemes="",
                onset=onset, duration=duration, pitch=pitch, detune=0,
                attributes={"muted": False, "evenSyllableDuration": True})
