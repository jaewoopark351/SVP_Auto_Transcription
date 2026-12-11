#20261210_kpopmodder: 선택한 WAV의 0초를 프로젝트 시간축에 놓은 근거와 배치 시각을 함께 제공한다.
import logging
from pathlib import PureWindowsPath

from .references import is_audio
from .tempo_map import TempoMap


def audio_alignment(doc, wav_path):
    selected = PureWindowsPath(wav_path)
    clock = TempoMap(doc)
    references = []
    for track in doc["tracks"]:
        for ref in [track.get("mainRef", {}), *track.get("groups", [])]:
            if not is_audio(ref):
                continue
            audio = ref.get("audio")
            if not audio or not audio.get("filename"):
                continue
            name, offset = audio["filename"], ref.get("blickOffset", 0)
            if not isinstance(name, str) or type(offset) is not int:
                raise ValueError("오디오 참조의 filename 또는 blickOffset이 유효하지 않습니다.")
            references.append((name, offset))

    #20261210_kpopmodder: 보컬 분리 파일은 원곡과 파일명이 달라질 수 있다.
    # 다른 오디오의 원점이 하나로 일치할 때만 같은 곡의 스템으로 간주한다.
    # 두 배치가 서로 다를 때 하나를 고르면 전곡 타이밍이 잘못되므로 편집 전에 실패한다.
    exact = [(name, tick) for name, tick in references if PureWindowsPath(name) == selected]
    same_name = [(name, tick) for name, tick in references
                 if PureWindowsPath(name).name.casefold() == selected.name.casefold()]
    if exact:
        candidates, basis = exact, "exact_path"
    elif same_name:
        candidates, basis = same_name, "filename"
    else:
        candidates = references
        basis = "common_audio_origin" if references else "project_origin"
    origins = {tick for _, tick in candidates}
    if len(origins) > 1:
        times = ", ".join(f"{clock.to_seconds(t):.4f}초" for t in sorted(origins))
        raise ValueError(f"선택한 WAV의 시작 시각을 결정할 수 없습니다. SVP 오디오 배치가 다릅니다 ({times}).")
    seconds = clock.to_seconds(next(iter(origins), 0))
    stored_paths = list(dict.fromkeys(name for name, _ in candidates))
    logging.getLogger(__name__).info("audio_alignment basis=%s seconds=%s references=%d",
                                     basis, seconds, len(candidates))
    return dict(seconds=seconds, basis=basis, stored_paths=stored_paths)


def audio_offset(doc, wav_path):
    return audio_alignment(doc, wav_path)["seconds"]
