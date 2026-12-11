#20261210_kpopmodder: 작업별 취소 신호와 워커 이벤트를 소유하고 Tk 객체 접근을 UI 스레드로 제한한다.
import logging
import queue
import threading


#20261210_kpopmodder: 작업 하나에 워커, 취소 신호와 진행 큐를 묶어 다음 실행과 분리한다.
class Job:
    def __init__(self, run, svp, wav, directory):
        self.events = queue.SimpleQueue()
        self.cancel = threading.Event()
        self._thread = threading.Thread(target=self._execute, args=(run, svp, wav, directory), daemon=True)

    def start(self):
        self._thread.start()

    def _execute(self, run, svp, wav, directory):
        def progress(fraction, message):
            self.events.put(("progress", (fraction, message)))
        try:
            result = run(svp, wav, directory, progress=progress, cancelled=self.cancel.is_set)
        except InterruptedError as error:
            self.events.put(("cancelled", str(error)))
        except Exception as error:
            # 워커의 마지막 경계에서 예외를 GUI에 전달한다. 원인과 스택은 기존 로거에 보존한다.
            logging.getLogger(__name__).exception("채보 작업 실패")
            self.events.put(("error", f"{type(error).__name__}: {error}"))
        else:
            self.events.put(("done", result))
