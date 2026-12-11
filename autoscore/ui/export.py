#20261210_kpopmodder: 결과 SVP·보고서만 새 이름으로 복사해 원본 경로와 기존 파일을 보호한다.
import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile


def save_copy(source, destination, protected=()):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if destination in {Path(path).resolve() for path in protected if path}:
        raise ValueError("원본 파일과 다른 저장 위치를 선택하세요.")
    if source == destination:
        return destination
    if destination.exists():
        raise FileExistsError("이미 있는 파일입니다. 새 이름을 선택하세요.")
    # Windows rename은 기존 목적지를 덮어쓰지 않는다. 실패해도 완전한 결과만 공개한다.
    with NamedTemporaryFile(dir=destination.parent, prefix=".autoscore-", suffix=".tmp", delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        shutil.copyfile(source, temp_path)
        if os.name == "nt":
            temp_path.rename(destination)
        else:
            os.link(temp_path, destination)
    finally:
        temp_path.unlink(missing_ok=True)
    return destination
