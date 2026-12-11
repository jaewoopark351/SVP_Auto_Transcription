#20261210_kpopmodder: 입력 선택과 채보 작업을 연결하고 Tk 이벤트 스레드에서만 화면 상태를 적용한다.
import queue
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .export import save_copy
from .job import Job
from .playback_panel import PlaybackPanel
from .results_panel import ResultsPanel


#20261210_kpopmodder: Tk 메인 스레드가 현재 작업의 진행 이벤트만 받아 화면에 적용한다.
class TranscriptionWindow:
    def __init__(self, root, transcribe, output_dir):
        self.root = root
        self.run = transcribe
        self.job = None
        self.result = None
        self._inputs = ()
        self._poll_timer = None
        self._closing = False
        self.svp = tk.StringVar(root)
        self.wav = tk.StringVar(root)
        self.output = tk.StringVar(root, str(Path(output_dir).resolve()))
        self.status = tk.StringVar(root, "기존 SVP와 같은 곡의 보컬 WAV를 선택하세요.")
        self.progress = tk.DoubleVar(root, 0)
        root.title("다중 트랙 자동 채보 · Synthesizer V")
        root.minsize(720, 500)
        root.geometry("900x680")
        root.protocol("WM_DELETE_WINDOW", self.close)
        box = ttk.Frame(root, padding=16)
        box.pack(expand=True, fill="both")
        box.columnconfigure(0, weight=1)
        box.rowconfigure(5, weight=1)
        ttk.Label(box, text="다중 트랙 자동 채보", font=("맑은 고딕", 17, "bold")).grid(row=0, column=0, sticky="w")
        inputs = ttk.Frame(box, padding=(0,10,0,0))
        inputs.grid(row=1, column=0, sticky="ew")
        inputs.columnconfigure(1, weight=1)
        self.pickers = {}
        for index, (kind, label, variable) in enumerate((
            ("svp", "기존 SVP", self.svp), ("wav", "보컬 WAV", self.wav), ("output", "결과 폴더", self.output),
        )):
            ttk.Label(inputs, text=label).grid(row=index, column=0, sticky="w", padx=(0,8))
            ttk.Entry(inputs, textvariable=variable, state="readonly").grid(row=index, column=1, sticky="ew", pady=2)
            button = ttk.Button(inputs, text="선택…", command=lambda item=kind: self.choose(item))
            button.grid(row=index, column=2, padx=(8,0))
            self.pickers[kind] = button
        actions = ttk.Frame(box)
        actions.grid(row=2, column=0, sticky="ew", pady=(10,2))
        actions.columnconfigure(2, weight=1)
        self.start_button = ttk.Button(actions, text="전곡 자동 채보", command=self.start)
        self.start_button.grid(row=0, column=0)
        self.cancel_button = ttk.Button(actions, text="취소", command=self.cancel, state="disabled")
        self.cancel_button.grid(row=0, column=1, padx=6)
        ttk.Progressbar(actions, variable=self.progress, maximum=1).grid(row=0, column=2, sticky="ew", padx=(4,0))
        ttk.Label(box, textvariable=self.status, wraplength=830).grid(row=3, column=0, sticky="w", pady=(2,8))
        self.playback = PlaybackPanel(box)
        self.playback.grid(row=4, column=0, sticky="ew")
        self.results = ResultsPanel(box, self.playback.select_interval)
        self.results.grid(row=5, column=0, sticky="nsew", pady=8)
        export = ttk.Frame(box)
        export.grid(row=6, column=0, sticky="e")
        self.save_svp = ttk.Button(export, text="결과 SVP 저장…", command=lambda: self.export("svp_path"), state="disabled")
        self.save_svp.pack(side="left")
        self.save_report = ttk.Button(export, text="검증 보고서 저장…", command=lambda: self.export("report_path"), state="disabled")
        self.save_report.pack(side="left", padx=(6,0))

    def choose(self, kind):
        if self.job:
            return
        if kind == "output":
            path = filedialog.askdirectory(parent=self.root, title="결과를 저장할 폴더")
            if path:
                self.output.set(path)
            return
        suffix = "svp" if kind == "svp" else "wav"
        path = filedialog.askopenfilename(parent=self.root, title=f"{suffix.upper()} 선택",
                                          filetypes=[(suffix.upper(), f"*.{suffix}")])
        if path:
            (self.svp if kind == "svp" else self.wav).set(path)
            self.result = None
            self.results.clear()
            self.save_svp.configure(state="disabled")
            self.save_report.configure(state="disabled")
            self.playback.set_sources(self.wav.get(), {})
            self.status.set("파일 선택을 확인한 뒤 전곡 자동 채보를 시작하세요.")

    def start(self):
        if self.job:
            return
        svp, wav = Path(self.svp.get()), Path(self.wav.get())
        if not svp.is_file() or not wav.is_file():
            self.status.set("SVP 파일과 보컬 WAV 파일을 모두 선택하세요.")
            return
        self._inputs = (svp, wav)
        self.result = None
        self.results.clear()
        self.playback.set_sources(wav, {})
        self.progress.set(0)
        self.status.set("전곡 분석 준비 중…")
        for widget in [self.start_button, self.save_svp, self.save_report, *self.pickers.values()]:
            widget.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.job = Job(self.run, svp, wav, Path(self.output.get()))
        self.job.start()
        self._poll_timer = self.root.after(40, self._poll)

    def cancel(self):
        if self.job:
            self.job.cancel.set()
            self.cancel_button.configure(state="disabled")
            self.status.set("취소 요청을 보냈습니다. 작업을 정리하는 중…")

    def _poll(self):
        self._poll_timer = None
        job = self.job
        if job is None:
            return
        while True:
            try:
                action, value = job.events.get_nowait()
            except queue.Empty:
                break
            if action == "progress":
                if not job.cancel.is_set():
                    fraction, message = value
                    self.progress.set(max(0, min(1, fraction)))
                    self.status.set(message)
                continue
            self.job = None
            self.cancel_button.configure(state="disabled")
            for widget in [self.start_button, *self.pickers.values()]:
                widget.configure(state="normal")
            if self._closing:
                self.root.destroy()
                return
            if action == "done":
                self.result = value
                self.playback.set_sources(value["original_wav"], value["previews"])
                self.results.show(value)
                self.save_svp.configure(state="normal")
                self.save_report.configure(state="normal")
                self.progress.set(1)
                self.status.set(f"완료 · {value['svp_path']}")
            elif action == "cancelled":
                self.status.set("채보 작업을 취소했습니다.")
            else:
                self.status.set(f"채보 실패 · {value}")
            return
        self._poll_timer = self.root.after(80, self._poll)

    def export(self, key):
        if not self.result:
            return
        source = Path(self.result[key])
        destination = filedialog.asksaveasfilename(parent=self.root, title="새 파일로 저장",
            initialdir=str(source.parent), initialfile=source.name, defaultextension=source.suffix,
            filetypes=[(source.suffix[1:].upper(), "*" + source.suffix)])
        if destination:
            try:
                target = save_copy(source, destination, self._inputs)
                self.status.set(f"저장 완료 · {target}")
            except (OSError, ValueError) as error:
                self.status.set(str(error))

    def close(self):
        self._closing = True
        self.playback.close()
        if self.job:
            self.cancel()
            return
        if self._poll_timer is not None:
            self.root.after_cancel(self._poll_timer)
        self.root.destroy()
