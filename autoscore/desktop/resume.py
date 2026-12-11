#20261210_kpopmodder: 명시한 입력의 지문과 게시된 결과 폴더를 대조한 뒤 이전 검토 상태를 연다.
import json
import math
from pathlib import Path
import re

from ..reporting.files import fingerprint


def published_file(value, folder, suffix):
    path = Path(value)
    if not path.is_absolute() or path.parent != folder or path.suffix.lower() != suffix:
        raise ValueError("결과 파일 경로가 작업 폴더와 일치하지 않습니다.")
    resolved = path.resolve(strict=True)
    if resolved.parent != folder or resolved.suffix.lower() != suffix or not resolved.is_file():
        raise ValueError("결과 파일을 확인할 수 없습니다.")
    return resolved


def _review_data(result):
    def seconds(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    reviews, stats = result["reviews"], result["stats"]
    if not isinstance(reviews, list) or not isinstance(stats, dict):
        raise ValueError("검토 데이터 형식이 올바르지 않습니다.")
    for key in ("corrected_notes", "new_notes", "new_tracks", "review_count"):
        if type(stats[key]) is not int or stats[key] < 0:
            raise ValueError("채보 결과의 집계를 확인할 수 없습니다.")
    duration = stats["review_duration"]
    if not seconds(duration) or len(reviews) != stats["review_count"]:
        raise ValueError("검토 구간의 집계가 일치하지 않습니다.")
    for row in reviews:
        start, end = row["start"], row["end"]
        reasons = row.get("reasons", [])
        if not (seconds(start) and seconds(end) and start < end
                and isinstance(row["reason"], str) and isinstance(reasons, list)
                and all(isinstance(reason, str) for reason in reasons)):
            raise ValueError("검토 구간의 시각이나 사유가 올바르지 않습니다.")


def restore(report, svp, wav):
    source, audio = Path(svp).resolve(strict=True), Path(wav).resolve(strict=True)
    manifest = Path(report).resolve(strict=True)
    folder = manifest.parent
    if manifest.name != "report.json" or not re.fullmatch(r"transcription-[0-9a-f]{12}", folder.name):
        raise ValueError("자동 채보 결과 폴더의 report.json을 선택하세요.")
    with manifest.open(encoding="utf-8") as stream:
        data = json.load(stream)
    job_id = data["job_id"]
    if (not re.fullmatch(r"[0-9a-f]{32}", job_id) or folder.name != f"transcription-{job_id[:12]}"
            or data["verification"]["status"] != "PASS"):
        raise ValueError("검증이 완료된 채보 작업을 확인할 수 없습니다.")

    result = data["result"]
    if published_file(result["report_path"], folder, ".json") != manifest:
        raise ValueError("보고서 경로가 일치하지 않습니다.")
    output_svp = published_file(result["svp_path"], folder, ".svp")
    if output_svp.name != f"{source.stem}_다중트랙.svp" or Path(result["original_wav"]) != audio:
        raise ValueError("원본 입력의 이름이나 위치가 일치하지 않습니다.")
    if data["inputs"] != {"svp": fingerprint(source), "wav": fingerprint(audio)}:
        raise ValueError("원본 파일의 지문이 보고서와 일치하지 않습니다.")
    previews = result["previews"]
    if not isinstance(previews, dict) or "original" in previews:
        raise ValueError("미리 듣기 목록이 올바르지 않습니다.")
    for path in previews.values():
        published_file(path, folder, ".wav")
    _review_data(result)
    return result, job_id, str(folder.parent)
