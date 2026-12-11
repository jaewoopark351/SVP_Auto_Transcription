//20261210_kpopmodder: 검증 보고서 수치와 결과 파일 내보내기를 같은 실행 결과에 연결한다.
import { Button } from "@fluentui/react-components";
import { ArrowDownload16Regular, Document16Regular } from "@fluentui/react-icons";
import type { ExportKind, Result } from "../types";

interface Props {
  result: Result | null;
  disabled: boolean;
  onExport: (kind: ExportKind) => void;
}

export default function SummaryPanel({ result, disabled, onExport }: Props) {
  const stats = result?.stats;
  const rows = [
    ["교정한 음표", stats?.corrected_notes.toLocaleString("ko-KR"), "개"],
    ["추가한 음표", stats?.new_notes.toLocaleString("ko-KR"), "개"],
    ["새 트랙", stats?.new_tracks.toLocaleString("ko-KR"), "개"],
    ["검토 시간", stats?.review_duration.toFixed(1), "초"],
  ];
  return <section className="panel summary-panel" aria-labelledby="summary-heading">
    <h2 id="summary-heading">채보 결과</h2>
    <dl className="metrics">
      {rows.map(([label, value, unit]) => <div className="metric" key={label}>
        <dt>{label}</dt><dd>{value ?? "—"}{value !== undefined && <small>{unit}</small>}</dd>
      </div>)}
    </dl>
    <div className="export-actions">
      <Button id="export-svp" icon={<ArrowDownload16Regular />} disabled={!result || disabled}
        onClick={() => onExport("svp")}>결과 SVP 저장</Button>
      <Button id="export-report" appearance="subtle" icon={<Document16Regular />} disabled={!result || disabled}
        onClick={() => onExport("report")}>보고서 저장</Button>
    </div>
  </section>;
}
