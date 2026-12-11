#20261210_kpopmodder: 번들로 제공된 화면을 WebView2에서 열고 창을 닫으면 작업 자원을 회수한다.
from ctypes import WinDLL, byref, c_int, c_void_p, sizeof
from pathlib import Path

import webview

from .bridge import DesktopBridge


def _dark_caption(window):
    #20261210_kpopmodder: Windows가 지원하는 경우 시스템 제목 표시줄에도 어두운 색을 적용한다.
    enabled = c_int(1)
    handle = c_void_p(window.native.Handle.ToInt64())
    WinDLL("dwmapi").DwmSetWindowAttribute(handle, 20, byref(enabled), sizeof(enabled))


def create_window(project: Path, svp=None, wav=None, report=None):
    page = Path(__file__).with_name("assets").joinpath("index.html").read_text(encoding="utf-8")
    bridge = DesktopBridge(project, svp, wav, report)
    window = webview.create_window(
        "다중 트랙 자동 채보 | Synthesizer V", html=page, js_api=bridge,
        width=1120, height=800, min_size=(650, 480),
        background_color="#11151c", text_select=True,
    )
    bridge._bind_window(window)
    window.events.shown += _dark_caption
    window.events.closed += bridge._shutdown
    return window
