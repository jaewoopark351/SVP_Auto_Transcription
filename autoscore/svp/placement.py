#20261210_kpopmodder: 원본 그룹 저장 위치와 재생 인스턴스의 시간·음정 이동을 함께 추적한다.
from dataclasses import dataclass


#20261210_kpopmodder: 참조 인스턴스별 위치와 클립 경계를 원본 그룹의 데이터와 함께 추적한다.
@dataclass
class Placement:
    track: int
    slot: str
    path: tuple
    group: dict
    ref: dict
    visible: bool
    shared: bool = False

    @property
    def offset(self):
        return self.ref.get("blickOffset", 0)

    @property
    def transpose(self):
        return self.ref.get("pitchOffset", 0)

    def bounds(self, begin, end):
        left = self.ref.get("blickAbsoluteBegin", -1)
        right = self.ref.get("blickAbsoluteEnd", -1)
        return (max(begin, left) if left >= 0 else begin,
                min(end, right) if right >= 0 else end)

    def key(self, index):
        return f"{self.track}/{self.slot}/{index}"
