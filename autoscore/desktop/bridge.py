#20261210_kpopmodder: TypeScript 화면의 명령을 채보 작업·파일 대화상자·재생 소유자에게 전달한다.
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from ..pipeline import transcribe
from ..ui.export import save_copy
from .dialogs import NativeDialogs
from .playback import Playback
from .resume import published_file, restore
from .state import JobState


#20261210_kpopmodder: 화면에는 입력 선택·채보·저장·재생 명령만 공개한다.
class DesktopBridge:
    def __init__(self, project: Path, svp=None, wav=None, report=None):
        self._commands = RLock()
        self._closed = False
        self._modal = False
        self._dialogs = None
        self._playback = Playback()
        self._run = transcribe
        svp = str(Path(svp).resolve()) if svp else ""
        wav = str(Path(wav).resolve()) if wav else ""
        self._state = JobState(svp, wav, str(Path(project).resolve() / "outputs"))
        if report:
            if not svp or not wav:
                self._state.message("이전 결과를 열려면 기존 SVP와 보컬 WAV가 필요합니다.")
            else:
                try:
                    self._state.restored(*restore(report, svp, wav))
                except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
                    self._state.message(f"이전 결과를 열 수 없습니다. {error}")

    def _bind_window(self, window):
        self._dialogs = NativeDialogs(window)

    def _ready(self):
        if self._closed:
            raise RuntimeError("창을 닫는 중입니다.")
        if self._modal:
            raise RuntimeError("열려 있는 파일 대화상자를 확인하세요.")
        self._state.require_idle_worker()

    @contextmanager
    def _dialog(self):
        with self._commands:
            self._ready()
            if self._dialogs is None:
                raise RuntimeError("창이 아직 준비되지 않았습니다.")
            self._modal = True
        try:
            yield
        finally:
            with self._commands:
                self._modal = False

    def snapshot(self):
        return self._state.snapshot()

    def choose(self, kind):
        if kind not in ("svp", "wav", "output"):
            raise ValueError("선택할 항목을 확인하세요.")
        with self._dialog():
            current = self.snapshot()[kind]
            selected = self._dialogs.choose(kind, current)
            with self._commands:
                if selected and not self._closed:
                    path = Path(selected).resolve(strict=True)
                    if kind == "output" and not path.is_dir():
                        raise ValueError("결과를 저장할 폴더를 선택하세요.")
                    if kind != "output" and (path.suffix.lower() != f".{kind}" or not path.is_file()):
                        raise ValueError(f".{kind} 파일을 선택하세요.")
                    if kind != "output":
                        self._playback.reset()
                    self._state.select(kind, str(path))
                return self.snapshot()

    def start(self):
        with self._commands:
            self._ready()
            self._playback.reset()
            return self._state.start(self._run)

    def cancel(self):
        return self._state.cancel()

    def export_file(self, kind):
        suffixes = {"svp": ".svp", "report": ".json"}
        if kind not in suffixes:
            raise ValueError("저장할 결과 종류를 확인하세요.")
        with self._dialog():
            view = self.snapshot()
            result = view["result"]
            if result is None:
                raise ValueError("저장할 채보 결과가 없습니다.")
            folder = Path(result["report_path"]).parent
            source = published_file(result[f"{kind}_path"], folder, suffixes[kind])
            selected = self._dialogs.save(kind, source)
            with self._commands:
                if selected and not self._closed:
                    target = Path(selected)
                    if not target.suffix:
                        target = target.with_suffix(suffixes[kind])
                    if target.suffix.lower() != suffixes[kind]:
                        raise ValueError(f"{suffixes[kind]} 확장자로 저장하세요.")
                    saved = save_copy(source, target, protected=(view["svp"], view["wav"]))
                    self._state.message(f"저장했습니다. {saved}")
                return self.snapshot()

    def _audio_path(self, source):
        if self._closed:
            raise RuntimeError("창을 닫는 중입니다.")
        view = self.snapshot()
        if source == "original" and view["wav"]:
            return Path(view["wav"])
        result = view["result"]
        if result and isinstance(source, str) and source in result["previews"]:
            return published_file(result["previews"][source], Path(result["report_path"]).parent, ".wav")
        raise ValueError("미리 들을 음원을 선택하세요.")

    def audio_wave(self, source):
        with self._commands:
            path = self._audio_path(source)
        return self._playback.wave(path)

    def audio_play(self, source, start, end, loop_start=None):
        with self._commands:
            return self._playback.play(self._audio_path(source), start, end, loop_start)

    def audio_status(self):
        return self._playback.status()

    def audio_stop(self):
        return self._playback.stop()

    def _shutdown(self):
        with self._commands:
            self._closed = True
            self._state.cancel()
        try:
            self._playback.close()
        finally:
            self._state.finish()
