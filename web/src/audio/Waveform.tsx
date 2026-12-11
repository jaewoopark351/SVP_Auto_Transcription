//20261210_kpopmodder: 실제 WAV의 피크와 재생·검토 시각을 같은 초 단위 축에 그린다.
import { useMemo, useState } from "react";
import { clock } from "./transport";

type Props = {
  peaks: number[];
  duration: number;
  position: number;
  region: { start: number; end: number };
  onSeek: (time: number) => void;
};

export default function Waveform({ peaks, duration, position, region, onSeek }: Props) {
  const [drag, setDrag] = useState<number | null>(null);
  const ready = duration > 0 && peaks.length > 0;
  const time = Math.min(duration, Math.max(0, drag ?? position));
  const percent = (seconds: number) => duration > 0 ? Math.min(100, Math.max(0, seconds / duration * 100)) : 0;
  const bars = useMemo(() => {
    return peaks.map((peak, index) => {
      const x = (index + 0.5) * 1000 / peaks.length;
      const height = Math.sqrt(peak) * 35;
      return `M${x.toFixed(2)} ${(40 - height).toFixed(2)}v${(height * 2).toFixed(2)}`;
    }).join(" ");
  }, [peaks]);
  const toTime = (clientX: number, node: HTMLElement) => {
    const rect = node.getBoundingClientRect();
    return Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)) * duration;
  };
  const showRegion = duration > 0 && (region.start > 0 || region.end < duration - .001);

  return <div className="audio-wave-shell">
    <div className="audio-wave-track" role="slider" aria-label="미리 듣기 재생 위치"
      tabIndex={ready ? 0 : -1} aria-disabled={!ready} aria-valuemin={0} aria-valuemax={duration}
      aria-valuenow={Number(time.toFixed(3))} aria-valuetext={clock(time, true)}
      onPointerDown={e => {
        if (!ready || e.button !== 0) return;
        e.currentTarget.focus(); e.currentTarget.setPointerCapture(e.pointerId);
        setDrag(toTime(e.clientX, e.currentTarget));
      }}
      onPointerMove={e => { if (drag !== null) setDrag(toTime(e.clientX, e.currentTarget)); }}
      onPointerUp={e => {
        if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
        e.currentTarget.releasePointerCapture(e.pointerId); setDrag(null);
        onSeek(toTime(e.clientX, e.currentTarget));
      }}
      onPointerCancel={() => setDrag(null)}
      onKeyDown={e => {
        if (!ready) return;
        const step = e.shiftKey ? 10 : 1;
        const times: Record<string, number> = { ArrowLeft: time - step, ArrowDown: time - step,
          ArrowRight: time + step, ArrowUp: time + step, Home: 0, End: duration };
        if (Object.hasOwn(times, e.key)) {
          e.preventDefault(); onSeek(Math.min(duration, Math.max(0, times[e.key])));
        }
      }}>
      <svg aria-hidden="true" viewBox="0 0 1000 80" preserveAspectRatio="none">
        <path className="wave-baseline" d="M0 40H1000"/>
        <path className="wave-bars" d={bars} strokeWidth={1000 / Math.max(1, peaks.length) * .77}/>
      </svg>
      {showRegion && <span className="wave-region" style={{left: percent(region.start) + "%",
        width: percent(region.end - region.start) + "%"}}/>}
      {ready && <span className="wave-cursor" style={{left: `clamp(0px, ${percent(time)}%, calc(100% - 1px))`}}/>}
    </div>
    <div className="audio-wave-axis" aria-hidden="true">{[0, .25, .5, .75, 1].map(n =>
      <span key={n}>{ready ? clock(duration * n) : "–:––"}</span>)}</div>
  </div>;
}
