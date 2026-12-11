#20261210_kpopmodder: 독립 실행형 GUI를 프로젝트 경로 기준의 결과 폴더로 연다.
import tkinter as tk
from pathlib import Path

from .app import TranscriptionWindow
from ..pipeline import transcribe


def main():
    root = tk.Tk()
    TranscriptionWindow(root, transcribe, Path(__file__).resolve().parents[2] / "outputs")
    root.mainloop()


if __name__ == "__main__":
    main()
