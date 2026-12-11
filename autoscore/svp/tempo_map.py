#20261210_kpopmodder: 가사 프로젝트의 구간 누적 템포 변환 원칙을 채보의 양방향 시간축에 적용한다.
from bisect import bisect_right
from math import isfinite


BLICK_PER_QUARTER = 705_600_000


#20261210_kpopmodder: 한 곡의 템포 구간을 소유하고 초와 blick을 양방향으로 변환한다.
class TempoMap:
    def __init__(self, document):
        axis = document["time"]
        marks = axis["tempo"]
        if not marks or marks[0]["position"] != 0:
            raise ValueError("SVP의 첫 템포는 0 blick에서 시작해야 합니다.")
        self.positions = []
        self.seconds = []
        self.rates = []
        start = float(axis.get("startTimeSeconds", 0.0))
        if not isfinite(start):
            raise ValueError("프로젝트 시작 시각이 유효하지 않습니다.")
        for mark in marks:
            pos, bpm = mark["position"], mark["bpm"]
            if type(pos) is not int or not isfinite(bpm) or bpm <= 0:
                raise ValueError("유효하지 않은 SVP 템포 표식입니다.")
            if self.positions:
                if pos <= self.positions[-1]:
                    raise ValueError("SVP 템포 위치가 증가해야 합니다.")
                start += (pos - self.positions[-1]) / self.rates[-1]
            self.positions.append(pos)
            self.seconds.append(start)
            self.rates.append(BLICK_PER_QUARTER * bpm / 60.0)

    def to_seconds(self, blick):
        index = max(0, bisect_right(self.positions, blick) - 1)
        return self.seconds[index] + (blick - self.positions[index]) / self.rates[index]

    def to_blick(self, seconds):
        if not isfinite(seconds):
            raise ValueError("음표 시각은 유한해야 합니다.")
        index = max(0, bisect_right(self.seconds, seconds) - 1)
        return self.positions[index] + round((seconds - self.seconds[index]) * self.rates[index])
