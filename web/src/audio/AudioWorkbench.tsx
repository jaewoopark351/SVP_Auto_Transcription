//20261210_kpopmodder: 원곡과 성부별 비교 음원을 동일한 파형·구간 컨트롤로 재생한다.
import { useEffect, useState } from "react";
import { Button, Select } from "@fluentui/react-components";
import { ArrowRepeatAll20Regular, MusicNote220Regular, Pause20Filled, Play20Filled, Stop20Regular } from "@fluentui/react-icons";
import { clock } from "./transport";
import { usePreview } from "./usePreview";
import type { Interval } from "./usePreview";
import Waveform from "./Waveform";
import "./audio.css";

type Props = { wav: string; previews: Record<string,string>; selection: Interval | null; sessionKey: string };
const seconds = (value: number) => String(Number(value.toFixed(3)));

export default function AudioWorkbench({wav, previews, selection, sessionKey}: Props) {
  const p = usePreview(wav, sessionKey, selection);
  const [start, setStart] = useState("0");
  const [end, setEnd] = useState("0");
  useEffect(() => { setStart(seconds(p.region.start)); setEnd(seconds(p.region.end)); }, [p.region]);
  const ready = p.duration > 0 && p.peaks.length > 0;
  const commit = () => {
    if (start === seconds(p.region.start) && end === seconds(p.region.end)) return;
    p.updateRegion({start: start.trim() ? Number(start) : NaN, end: end.trim() ? Number(end) : NaN});
  };
  return <section className="panel audio-panel" aria-labelledby="preview-heading">
    <div className="audio-panel-heading">
      <h2 id="preview-heading"><MusicNote220Regular aria-hidden="true"/>미리 듣기</h2>
      <Select aria-label="미리 듣기 음원" size="small" value={p.source} disabled={!wav}
        onChange={(_, data) => p.selectSource(data.value)}>
        <option value="original">원곡 보컬</option>
        {Object.keys(previews).filter(key => key !== "original" && key !== "원곡 보컬").map(key =>
          <option key={key} value={key}>{key}</option>)}
      </Select>
    </div>
    <Waveform peaks={p.peaks} duration={p.duration} position={p.position} region={p.region} onSeek={p.seek}/>
    <div className="audio-transport">
      <Button appearance="primary" size="small" icon={p.playing ? <Pause20Filled/> : <Play20Filled/>}
        disabled={!ready} onClick={() => p.playing ? p.halt() : p.play()}>{p.playing ? "일시정지" : "재생"}</Button>
      <Button appearance="subtle" size="small" icon={<Stop20Regular/>} disabled={!ready}
        title="정지" aria-label="정지" onClick={() => p.halt(true)}/>
      <div className="audio-time"><strong>{clock(p.position, true)}</strong><span>/</span>{clock(p.duration, true)}</div>
    </div>
    <div className="audio-region-controls">
      <Button appearance={p.loop ? "primary" : "subtle"} size="small" aria-pressed={p.loop}
        icon={<ArrowRepeatAll20Regular/>} disabled={!ready} onClick={() => p.changeLoop(!p.loop)}>구간 반복</Button>
      <div className="audio-region-times" onKeyDown={e => {
        if (e.key === "Enter" && e.target instanceof HTMLInputElement) e.target.blur();
      }}>
        <label>시작<span><input type="number" min="0" max={p.duration} step="0.001" disabled={!ready}
          aria-label="구간 시작(초)" value={start} onChange={e => setStart(e.target.value)} onBlur={commit}/>초</span></label>
        <label>끝<span><input type="number" min="0" max={p.duration} step="0.001" disabled={!ready}
          aria-label="구간 끝(초)" value={end} onChange={e => setEnd(e.target.value)} onBlur={commit}/>초</span></label>
      </div>
    </div>
    {p.error && <div className="audio-error" role="alert">{p.error}</div>}
  </section>;
}
