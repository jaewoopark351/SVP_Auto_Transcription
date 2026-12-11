#20261210_kpopmodder: 웹 화면이 공유하는 입력·진행 상태와 작업 스레드의 수명을 관리한다.
from copy import deepcopy
import logging
from threading import Event, RLock, Thread
from uuid import uuid4


#20261210_kpopmodder: 워커당 하나의 취소 신호와 스냅샷을 유지해 화면 갱신 중 상태가 섞이지 않게 한다.
class JobState:
    def __init__(self, svp, wav, output):
        self._lock = RLock()
        self._thread = None
        self._cancel = Event()
        self._view = dict(svp=svp, wav=wav, output=output, phase="idle", progress=0.0,
                          message="입력 파일을 확인하세요.", jobId=None, result=None)

    def snapshot(self):
        with self._lock:
            return deepcopy(self._view)

    def message(self, text):
        with self._lock:
            self._view["message"] = text

    def select(self, kind, path):
        with self._lock:
            self._view[kind] = path
            #20261210_kpopmodder: 저장 위치 선택은 다음 작업에만 적용해 이미 게시된 검토·내보내기를 보존한다.
            if kind != "output":
                self._view.update(phase="idle", progress=0.0, message="입력 파일을 확인하세요.",
                                  jobId=None, result=None)

    def restored(self, result, job_id, output):
        with self._lock:
            self._view.update(phase="done", progress=1.0, message="저장된 채보 결과를 열었습니다.",
                              output=output, jobId=job_id, result=result)

    def require_idle_worker(self):
        with self._lock:
            if self._view["phase"] in {"running", "cancelling"}:
                raise RuntimeError("채보가 끝난 뒤 다시 시도하세요.")

    def start(self, run):
        with self._lock:
            self.require_idle_worker()
            args = (self._view["svp"], self._view["wav"], self._view["output"])
            if not all(args):
                raise ValueError("기존 SVP와 보컬 WAV, 결과 폴더를 선택하세요.")
            self._cancel = Event()
            self._view.update(phase="running", progress=0.0, jobId=uuid4().hex,
                              message="자동 채보를 시작합니다.", result=None)
            self._thread = Thread(target=self._execute, args=(run, args), name="autoscore-desktop-job",
                                  daemon=False)
            try:
                self._thread.start()
            except RuntimeError:
                self._thread = None
                self._view.update(phase="failed", message="채보 작업을 시작할 수 없습니다.")
                raise
            return self.snapshot()

    def _progress(self, fraction, message):
        with self._lock:
            if self._view["phase"] == "running":
                self._view["progress"] = max(self._view["progress"], min(1.0, float(fraction)))
                self._view["message"] = str(message)

    def _execute(self, run, args):
        try:
            result = run(*args, progress=self._progress, cancelled=self._cancel.is_set)
        except InterruptedError as error:
            with self._lock:
                self._view.update(phase="cancelled", message=str(error) or "채보를 취소했습니다.")
        except Exception as error:
            logging.getLogger(__name__).exception("데스크톱 채보 작업 실패")
            with self._lock:
                self._view.update(phase="failed", message=f"{type(error).__name__}: {error}")
        else:
            # 게시가 먼저 끝난 경우 늦게 도착한 취소가 완성된 결과를 숨기지 않게 한다.
            with self._lock:
                self._view.update(phase="done", progress=1.0, message="전곡 자동 채보를 완료했습니다.",
                                  result=result)

    def cancel(self):
        with self._lock:
            if self._view["phase"] == "running":
                self._cancel.set()
                self._view.update(phase="cancelling", message="채보를 취소하는 중입니다.")
            return self.snapshot()

    def finish(self):
        self.cancel()
        with self._lock:
            thread = self._thread
        if thread:
            thread.join()
