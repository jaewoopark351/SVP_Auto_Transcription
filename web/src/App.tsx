//20261210_kpopmodder: 채보 작업, 재생기와 검토 목록을 같은 결과 식별자로 연결한다.
import { useRef, useState } from "react";
import { FluentProvider, webDarkTheme } from "@fluentui/react-components";
import AudioWorkbench from "./audio/AudioWorkbench";
import InputPanel from "./files/InputPanel";
import ReviewPanel from "./review/ReviewPanel";
import SummaryPanel from "./results/SummaryPanel";
import { useDesktop } from "./session/useDesktop";
import type { Phase } from "./types";

const phaseText: Record<Phase, string> = {
  idle: "대기 중", running: "채보 진행 중", done: "채보 완료",
  cancelling: "취소 중", cancelled: "취소됨", failed: "채보 실패",
};
const emptyPreviews: Record<string, string> = {};
const theme = {
  ...webDarkTheme,
  colorNeutralBackground1: "#191e27", colorNeutralBackground2: "#151a23",
  colorNeutralBackground3: "#202734", colorNeutralForeground1: "#edf1f7",
  colorNeutralForeground2: "#c3ccdb", colorNeutralForeground3: "#a0aabd",
  colorNeutralStroke1: "#455166", colorNeutralStroke2: "#303744",
  colorBrandBackground: "#306fb0", colorBrandBackgroundHover: "#3476b7",
  colorBrandBackgroundPressed: "#24659f", colorBrandForeground1: "#85bdff",
  colorBrandStroke1: "#77b4ff", colorStrokeFocus2: "#a3ceff",
  fontFamilyBase: '"Segoe UI Variable Text","Segoe UI","Malgun Gothic",sans-serif',
};

export default function App() {
  const { state, connected, pending, error, act } = useDesktop();
  const [picked, setPicked] = useState<{ session: string; index: number; start: number; end: number; serial: number } | null>(null);
  const serial = useRef(0);
  const working = state.phase === "running" || state.phase === "cancelling";
  const session = `${state.wav}\u0000${state.result?.report_path ?? state.jobId}`;
  const currentSelection = picked?.session === session ? picked : null;
  const reviews = state.result?.reviews ?? [];
  const pickReview = (index: number) => {
    const { start, end } = reviews[index];
    setPicked({ session, index, start, end, serial: ++serial.current });
  };
  const restoreIssue = state.phase === "idle" && state.message.startsWith("이전 결과");
  const failed = Boolean(error) || state.phase === "failed" || restoreIssue;
  const notice = error || (failed || state.phase === "cancelled" || state.message.startsWith("저장했습니다.")
    ? state.message : "");
  return <FluentProvider theme={theme} className="app-shell">
    <header className="app-header">
      <div className="header-inner">
        <div className="app-identity">
          <span className="brand-mark" aria-hidden="true"><i/><i/><i/><i/><i/></span>
          <div><div className="application-context">Synthesizer V</div><h1>다중 트랙 자동 채보</h1></div>
        </div>
        <div className="phase-pill" id="app-phase" role="status" data-phase={state.phase}>
          <i aria-hidden="true" />{connected ? phaseText[state.phase] : "연결 중"}
        </div>
      </div>
    </header>
    <main className="workbench">
      {notice && <div className={`notice ${failed ? "notice-error" : ""}`}
        role={failed ? "alert" : "status"} title={notice}>{notice}</div>}
      <div className="left-column">
        <InputPanel state={state} connected={connected} locked={pending}
          choose={kind => void act(bridge => bridge.choose(kind))}
          start={() => void act(bridge => bridge.start())} cancel={() => void act(bridge => bridge.cancel())} />
        <SummaryPanel result={state.result} disabled={pending || working}
          onExport={kind => void act(bridge => bridge.export_file(kind))} />
      </div>
      <div className="right-column">
        <AudioWorkbench wav={state.wav} previews={state.result?.previews ?? emptyPreviews}
          selection={currentSelection} sessionKey={session} />
        <ReviewPanel completed={Boolean(state.result)} reviews={reviews} selected={currentSelection?.index ?? null} pick={pickReview} />
      </div>
    </main>
  </FluentProvider>;
}
