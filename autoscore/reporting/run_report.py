#20261210_kpopmodder: 재파싱한 결과의 실제 수치와 입력 식별자를 GUI·JSON에 같은 값으로 전달한다.
from pathlib import Path

from .. import __version__
from .files import fingerprint, write_json


def record(staging, final, output, previews, reviews, verification, source, wav, analysis):
    stats = dict(corrected_notes=verification["corrected_notes"], new_notes=verification["added_notes"],
                 new_tracks=verification["added_tracks"], review_count=len(reviews),
                 review_duration=sum(row["end"] - row["start"] for row in reviews))
    published = {label: str(final / Path(path).relative_to(staging)) for label, path in previews.items()}
    result = dict(svp_path=str(final / output.name), report_path=str(final / "report.json"),
                  original_wav=str(wav), previews=published, reviews=reviews, stats=stats)
    write_json(staging / "report.json", dict(
        version=__version__, inputs=dict(svp=fingerprint(source), wav=fingerprint(wav)),
        result=result, verification=verification, preview_kind="합성 음표 가이드 톤",
        studio_check="NOT_RUN", **analysis,
    ))
    return result
