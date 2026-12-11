#20261210_kpopmodder: 동시에 실행한 작업과 취소한 작업이 서로의 결과를 덮어쓰지 않게 한다.
from contextlib import contextmanager
from shutil import rmtree


@contextmanager
def result_directory(root, run_id):
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    final = root / f"transcription-{run_id[:12]}"
    #20261210_kpopmodder: Windows에서 TemporaryDirectory의 사용자 전용 ACL이
    # rename 뒤에도 남아 작업자와 다른 계정의 Studio가 완성본을 열지 못했다.
    # 일반 하위 폴더로 생성해 사용자가 선택한 결과 폴더의 권한을 상속한다.
    staged = root / f".autoscore-{run_id}"
    staged.mkdir()
    try:
        yield staged, final
        # 검증·렌더링·보고서 저장까지 끝난 경우만 같은 파일시스템에서 일괄 게시한다.
        staged.rename(final)
    finally:
        if staged.exists() and staged.resolve().parent == root and staged.resolve() == staged:
            rmtree(staged)
