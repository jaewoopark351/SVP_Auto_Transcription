#20261210_kpopmodder: 같은 음원 시각에서 원곡·트랙별 미리 듣기와 선택 구간 반복을 조작한다.
import tkinter as tk
from tkinter import ttk
import wave

from .audio_player import AudioPlayer


def clock_text(seconds):
    seconds = max(0.0, seconds)
    return f"{int(seconds // 60):02d}:{seconds % 60:05.2f}"


#20261210_kpopmodder: 원곡과 가이드 톤을 비교할 때 같은 구간과 재생 위치를 유지한다.
class PlaybackPanel(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text="미리 듣기", padding=10)
        self.player = AudioPlayer()
        self.sources = {}
        self.duration = 0.0
        self._timer = None
        self._dragging = False
        self.choice = tk.StringVar(self)
        self.cursor = tk.DoubleVar(self, 0)
        self.position_text = tk.StringVar(self, "00:00.00")
        self.repeat = tk.BooleanVar(self)
        self.start_text = tk.StringVar(self, "0.00")
        self.end_text = tk.StringVar(self, "0.00")
        self.notice = tk.StringVar(self)
        self.columnconfigure(1, weight=1)
        self.selector = ttk.Combobox(self, textvariable=self.choice, state="readonly", width=24)
        self.selector.grid(row=0, column=0, sticky="w")
        self.selector.bind("<<ComboboxSelected>>", self._switch)
        self.seekbar = ttk.Scale(self, from_=0, to=1, variable=self.cursor)
        self.seekbar.grid(row=0, column=1, sticky="ew", padx=10)
        self.seekbar.bind("<ButtonPress-1>", self._drag)
        self.seekbar.bind("<ButtonRelease-1>", self._release)
        self.seekbar.bind("<KeyRelease>", self._release)
        ttk.Label(self, textvariable=self.position_text).grid(row=0, column=2)
        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, columnspan=3, pady=(8,0), sticky="w")
        self.play_button = ttk.Button(bar, text="재생", command=self.play)
        self.play_button.pack(side="left")
        ttk.Button(bar, text="정지", command=self.stop).pack(side="left", padx=4)
        ttk.Checkbutton(bar, text="구간 반복", variable=self.repeat, command=self._repeat_changed).pack(side="left", padx=6)
        ttk.Label(bar, text="시작(초)").pack(side="left")
        ttk.Entry(bar, textvariable=self.start_text, width=8).pack(side="left", padx=4)
        ttk.Label(bar, text="끝(초)").pack(side="left")
        ttk.Entry(bar, textvariable=self.end_text, width=8).pack(side="left", padx=4)
        ttk.Label(self, textvariable=self.notice).grid(row=2, column=0, columnspan=3, sticky="w")

    def set_sources(self, original, previews):
        self.close()
        self.sources = {"원곡 보컬": str(original), **previews} if original else {}
        self.selector.configure(values=tuple(self.sources))
        self.choice.set(next(iter(self.sources), ""))
        self.duration = 0.0
        # 생성한 PCM WAV는 원곡과 길이가 같다. 장치가 없어도 구간 선택과 저장은 계속 가능하다.
        for path in [*previews.values(), original]:
            if not path:
                continue
            try:
                with wave.open(str(path), "rb") as wav:
                    self.duration = wav.getnframes() / wav.getframerate()
                break
            except (OSError, wave.Error, EOFError):
                continue
        self.repeat.set(False)
        self.start_text.set("0.00")
        self.end_text.set(f"{self.duration:.3f}")
        self.seekbar.configure(to=max(self.duration, 0.001))
        self._position(0)
        self.notice.set("")

    def select_interval(self, start, end):
        end = min(float(end), self.duration)
        start = min(end, max(0.0, float(start)))
        self.start_text.set(f"{start:.3f}")
        self.end_text.set(f"{end:.3f}")
        self.seek(start)

    def _position(self, value):
        self.cursor.set(value)
        self.position_text.set(clock_text(value))

    def _drag(self, _event):
        self._dragging = True

    def _release(self, _event):
        self._dragging = False
        self.seek(self.cursor.get())

    def seek(self, value):
        self._position(max(0, min(self.duration, value)))
        if self._timer is not None:
            self.play()

    def _switch(self, _event):
        if self._timer is not None:
            self.play()

    def _repeat_changed(self):
        if self._timer is not None:
            self.play()

    def play(self):
        if not self.sources:
            return
        try:
            self.stop()
            self.player.open(self.sources[self.choice.get()])
            limit = self.player.duration
            self.duration = limit
            self.seekbar.configure(to=max(limit, 0.001))
            start = self.cursor.get()
            if self.repeat.get():
                a = max(0.0, float(self.start_text.get()))
                limit = min(limit, float(self.end_text.get()))
                if not 0 <= a < limit:
                    raise ValueError("반복 구간의 시작과 끝을 확인하세요.")
                if not a <= start < limit:
                    start = a
            elif start >= limit - 0.002:
                start = 0.0
            self.player.play(start, limit)
            self._position(start)
            self.notice.set("")
            self._timer = self.after(80, self._tick)
        except (OSError, ValueError, KeyError) as error:
            self.notice.set(str(error))

    def _tick(self):
        self._timer = None
        try:
            if not self._dragging:
                self._position(self.player.position())
            if self.player.playing():
                self._timer = self.after(80, self._tick)
            elif self.repeat.get():
                self._position(float(self.start_text.get()))
                self.play()
        except (OSError, ValueError) as error:
            self.notice.set(str(error))

    def stop(self):
        if self._timer is not None:
            self.after_cancel(self._timer)
            self._timer = None
        try:
            self.player.stop()
        except OSError as error:
            self.notice.set(str(error))

    def close(self):
        self.stop()
        try:
            self.player.close()
        except OSError as error:
            self.notice.set(str(error))
