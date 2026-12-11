//20261210_kpopmodder: 파일 선택 대화상자를 여는 버튼과 실행·취소 가능 상태를 연결한다.
import { Button, ProgressBar } from "@fluentui/react-components";
import { ChevronRight16Regular, Document20Regular, Folder20Regular, MusicNote220Regular, Play16Filled, Stop16Regular } from "@fluentui/react-icons";
import type { InputKind, Snapshot } from "../types";

interface Props {
  state: Snapshot;
  locked: boolean;
  connected: boolean;
  choose: (kind: InputKind) => void;
  start: () => void;
  cancel: () => void;
}

const fields = [
  { key: "svp", label: "기존 SVP", icon: <Document20Regular />, prompt: "프로젝트 파일 선택" },
  { key: "wav", label: "보컬 WAV", icon: <MusicNote220Regular />, prompt: "보컬 음원 선택" },
  { key: "output", label: "결과 폴더", icon: <Folder20Regular />, prompt: "저장할 폴더 선택" },
] as const;

export default function InputPanel({ state, locked, connected, choose, start, cancel }: Props) {
  const working = state.phase === "running" || state.phase === "cancelling";
  return <section className="panel file-panel" aria-labelledby="files-heading">
    <h2 id="files-heading">작업 파일</h2>
    <div className="file-list">
      {fields.map(({ key, label, icon, prompt }) => {
        const path = state[key] || "";
        const name = path.split(/[\\/]/).filter(Boolean).pop() || path;
        return <div key={key} className="file-item">
          <label htmlFor={`source-${key}`}>{label}</label>
          <button id={`source-${key}`} className="picker" type="button"
            disabled={!connected || locked || working} title={path || prompt}
            aria-label={`${label} 선택 · ${path || prompt}`} onClick={() => choose(key)}>
            <span className="file-icon">{icon}</span>
            <span className={`picker-value ${!path ? "empty-value" : ""}`}>{key === "output" && path ? path : name || prompt}</span>
            <ChevronRight16Regular className="picker-arrow" />
          </button>
        </div>;
      })}
    </div>
    {working && <div className="run-progress">
      <div><span>{state.message || "채보 진행 중"}</span><b>{Math.round(state.progress * 100)}%</b></div>
      <ProgressBar aria-label="채보 진행률" value={Math.max(0, Math.min(1, state.progress))} />
    </div>}
    {working
      ? <Button id="cancel" className="run-button" icon={<Stop16Regular />} onClick={cancel}
          disabled={locked || state.phase === "cancelling"}>{state.phase === "cancelling" ? "취소 중…" : "채보 취소"}</Button>
      : <Button id="transcribe" appearance="primary" className="run-button" icon={<Play16Filled />} onClick={start}
          disabled={!connected || locked || !state.svp || !state.wav || !state.output}>전곡 자동 채보</Button>}
  </section>;
}
