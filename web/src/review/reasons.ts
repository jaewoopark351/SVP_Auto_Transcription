//20261210_kpopmodder: 원본 보고서 사유 코드는 유지하고 검토 화면에서 한국어로 표시한다.
import type { Review } from "../types";

const labels: Record<string, string> = {
  weak_candidate: "새 음표를 추가할 근거가 약함",
  shared_group: "그룹을 여러 위치에서 사용해 원음표 유지",
  ambiguous_pitch: "여러 음높이가 비슷한 근거로 검출됨",
  ambiguous_voice: "어느 성부에 이어지는 음인지 불명확함",
  competing_voice: "서로 다른 성부가 같은 음을 교정 후보로 선택함",
  insufficient_pitch_evidence: "기존 음높이를 확인할 근거가 부족함",
};

export function describeReview(row: Review): string {
  const codes = row.reasons?.length ? row.reasons : row.reason.split(" · ");
  return codes.map(code => labels[code] || (/[가-힣]/.test(code) ? code : `추가 검토 필요 (${code.replace(/_/g, " ")})`)).join(" · ");
}

export function timecode(seconds: number): string {
  const centiseconds = Math.max(0, Math.round(seconds * 100));
  const minutes = String(Math.floor(centiseconds / 6000)).padStart(2, "0");
  const rest = String(Math.floor(centiseconds / 100) % 60).padStart(2, "0");
  return `${minutes}:${rest}.${String(centiseconds % 100).padStart(2, "0")}`;
}
