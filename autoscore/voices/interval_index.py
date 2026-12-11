#20261210_kpopmodder: 길이가 서로 다른 음표에서 같은 시간에 울리는 항목을 찾는다.
from bisect import bisect_left, bisect_right
from itertools import accumulate


#20261210_kpopmodder: 정렬된 시작 시각과 종료 최댓값으로 긴 지속음도 빠짐없이 찾는다.
class IntervalIndex:
    def __init__(self, notes):
        self.notes = sorted(notes, key=lambda note: note["start"])
        self.starts = [note["start"] for note in self.notes]
        self.max_ends = list(accumulate((note["end"] for note in self.notes), max))

    def between(self, start, end):
        left = bisect_right(self.max_ends, start)
        right = bisect_left(self.starts, end)
        return [note for note in self.notes[left:right] if note["end"] > start]
