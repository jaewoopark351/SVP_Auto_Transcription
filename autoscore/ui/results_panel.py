#20261210_kpopmodder: 채보 통계와 구간별 검토 목록을 표시하고 선택 시 원곡 시각을 전달한다.
import tkinter as tk
from tkinter import ttk

from .playback_panel import clock_text


def _reason_text(row):
    labels = {
        "weak_candidate": "새 음표를 추가할 근거가 약함",
        "shared_group": "그룹을 여러 위치에서 사용해 원음표 유지",
        "ambiguous_pitch": "여러 음높이가 비슷한 근거로 검출됨",
        "ambiguous_voice": "어느 성부에 이어지는 음인지 불명확함",
        "competing_voice": "서로 다른 성부가 같은 음을 교정 후보로 선택함",
        "insufficient_pitch_evidence": "기존 음높이를 확인할 근거가 부족함",
    }
    # 보고서에는 원 판정 코드를 남기고 화면에서만 번역한다. 새 코드도 읽거나 검색할 수 있다.
    codes = row.get("reasons") or str(row.get("reason", "")).split(" · ")
    def describe(code):
        if code in labels:
            return labels[code]
        if code and not code.isascii():
            return code
        if code:
            return f"추가 검토 필요 ({code.replace('_', ' ')})"
        return "추가 검토 필요"
    return " · ".join(describe(code) for code in codes)


#20261210_kpopmodder: 겹침을 병합한 검토 구간을 표시하고 선택 시 원음 위치를 전달한다.
class ResultsPanel(ttk.LabelFrame):
    def __init__(self, parent, select_interval):
        super().__init__(parent, text="검토할 구간", padding=10)
        self.summary = tk.StringVar(self)
        self._reviews = []
        self._select_interval = select_interval
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, textvariable=self.summary).grid(row=0, column=0, sticky="w", pady=(0,5))
        self.table = ttk.Treeview(self, columns=("time", "reason"), show="headings", height=6, selectmode="browse")
        self.table.heading("time", text="원곡 구간")
        self.table.heading("reason", text="검토 사유")
        self.table.column("time", width=170, stretch=False)
        self.table.column("reason", width=440)
        self.table.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self._select)

    def clear(self):
        self._reviews = []
        self.summary.set("")
        self.table.delete(*self.table.get_children())

    def show(self, result):
        self.clear()
        stats = result["stats"]
        self._reviews = result["reviews"]
        self.summary.set(
            f"교정 {stats['corrected_notes']}음   ·   추가 {stats['new_notes']}음 / {stats['new_tracks']}트랙"
            f"   ·   검토 {stats['review_count']}구간 / {stats['review_duration']:.1f}초"
        )
        for index, row in enumerate(self._reviews):
            interval = f"{clock_text(row['start'])} – {clock_text(row['end'])}"
            self.table.insert("", "end", iid=str(index), values=(interval, _reason_text(row)))

    def _select(self, _event):
        current = self.table.selection()
        if current:
            row = self._reviews[int(current[0])]
            self._select_interval(row["start"], row["end"])
