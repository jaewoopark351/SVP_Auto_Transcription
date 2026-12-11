#20261210_kpopmodder: 데스크톱 창에 연결된 Windows 기본 파일·폴더 대화상자를 연다.
from pathlib import Path


FILTERS = {"svp": "Synthesizer V (*.svp)", "wav": "WAV (*.wav)", "report": "JSON (*.json)"}


#20261210_kpopmodder: 운영체제가 사용자가 선택한 경로만 브리지에 넘겨준다.
class NativeDialogs:
    def __init__(self, window):
        self._window = window

    def choose(self, kind, current):
        from webview import FileDialog

        location = Path(current) if current else None
        directory = location if kind == "output" or not location else location.parent
        options = dict(directory=str(directory) if directory else "")
        if kind == "output":
            selected = self._window.create_file_dialog(FileDialog.FOLDER, **options)
        else:
            selected = self._window.create_file_dialog(FileDialog.OPEN, file_types=(FILTERS[kind],), **options)
        return self._path(selected)

    def save(self, kind, source):
        from webview import FileDialog

        selected = self._window.create_file_dialog(
            FileDialog.SAVE, directory=str(source.parent), save_filename=source.name,
            file_types=(FILTERS[kind],),
        )
        return self._path(selected)

    @staticmethod
    def _path(selected):
        if not selected:
            return None
        return Path(selected if isinstance(selected, str) else selected[0])
