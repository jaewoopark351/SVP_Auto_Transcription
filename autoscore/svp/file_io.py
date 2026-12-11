#20261210_kpopmodder: 원본을 읽기 전용으로 열고 검증 가능한 새 UTF-8 SVP만 게시한다.
import codecs
import json
import logging
import os
from pathlib import Path
import tempfile


def _invalid(value):
    raise ValueError(f"SVP JSON 숫자가 유효하지 않습니다: {value}")


def load(path):
    payload = Path(path).read_bytes().rstrip(b"\x00")
    data = json.loads(payload.decode("utf-8-sig"), parse_constant=_invalid)
    if not isinstance(data, dict) or not isinstance(data.get("tracks"), list):
        raise ValueError("SVP 문서에 tracks 배열이 필요합니다.")
    return data


def save(path, document, template_path=None):
    target = Path(path)
    if target.exists():
        raise FileExistsError(f"기존 파일을 보호합니다: {target}")
    raw = Path(template_path).read_bytes() if template_path is not None else b""
    prefix = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    suffix = raw[len(raw.rstrip(b"\x00")):]
    content = json.dumps(document, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".autoscore-", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(prefix + content.encode("utf-8") + suffix)
        if load(temporary) != document:
            raise ValueError("SVP 저장 후 재파싱 결과가 다릅니다.")
        #20261210_kpopmodder: Windows rename과 POSIX link는 기존 목적지에 실패한다.
        # 검사 이후 동일한 이름이 생성돼도 다른 작업의 결과를 덮어쓰지 않는다.
        if os.name == "nt":
            temporary.rename(target)
        else:
            os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    logging.getLogger(__name__).info("svp_saved filename=%s tracks=%d", target.name, len(document["tracks"]))
    return target
