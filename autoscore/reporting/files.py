#20261210_kpopmodder: 파일 식별과 분석 결과의 JSON 표현을 재현할 수 있게 한다.
import hashlib
import json
from pathlib import Path


def fingerprint(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return {"name": Path(path).name, "sha256": digest.hexdigest()}


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2),
                    encoding="utf-8")
