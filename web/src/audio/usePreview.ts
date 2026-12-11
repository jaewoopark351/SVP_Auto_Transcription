//20261210_kpopmodder: 소스·구간 변경 후 늦게 도착한 이전 장치 응답이 재생 위치를 되돌리지 않게 한다.
import { useCallback, useEffect, useRef, useState } from "react";
import { audioApi } from "./transport";
import type { DeviceState } from "./transport";

export type Interval = { start: number; end: number; serial: number };
type Region = { start: number; end: number };
const clamp = (value: number, end: number) => Math.max(0, Math.min(end, value));
const message = (err: unknown) => err instanceof Error ? err.message : String(err);

export function usePreview(wav: string, sessionKey: string, selection: Interval | null) {
  const [source, setSource] = useState("original");
  const [peaks, setPeaks] = useState<number[]>([]);
  const [duration, setDuration] = useState(0);
  const [position, setPosition] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [loop, setLoop] = useState(false);
  const [region, setRegion] = useState<Region>({ start: 0, end: 0 });
  const [error, setError] = useState("");
  const current = useRef({ source: "original", duration: 0, position: 0, playing: false,
    loop: false, region: { start: 0, end: 0 } });
  const generation = useRef(0);
  const waveGeneration = useRef(0);
  const chain = useRef(Promise.resolve());
  const cursor = useCallback((n: number) => { current.current.position = n; setPosition(n); }, []);
  const markPlaying = useCallback((v: boolean) => { current.current.playing = v; setPlaying(v); }, []);

  const dispatch = useCallback((action: () => Promise<DeviceState>, completed: (s: DeviceState) => void) => {
    const id = ++generation.current;
    chain.current = chain.current.then(async () => {
      if (id !== generation.current) return;
      try {
        const state = await action();
        if (id === generation.current) { setError(state.error || ""); completed(state); }
      } catch (err) {
        if (id === generation.current) { markPlaying(false); setError(message(err)); }
      }
    });
  }, [markPlaying]);

  const play = useCallback((requested?: number) => {
    const now = current.current;
    const end = now.loop ? Math.min(now.duration, now.region.end) : now.duration;
    const first = now.loop ? now.region.start : 0;
    if (end - first < .001) return;
    let from = requested ?? now.position;
    if (from < first || from >= end - .001) from = first;
    const key = now.source;
    const repeat = now.loop ? first : null;
    cursor(from);
    markPlaying(true);
    dispatch(() => audioApi().audio_play(key, from, end, repeat), state => markPlaying(state.playing));
  }, [cursor, markPlaying, dispatch]);

  const halt = useCallback((reset = false) => {
    markPlaying(false);
    dispatch(() => audioApi().audio_stop(), state => cursor(reset ? (current.current.loop ? current.current.region.start : 0) : state.position));
  }, [cursor, dispatch, markPlaying]);

  const seek = useCallback((time: number) => {
    const value = clamp(time, current.current.duration);
    cursor(value);
    if (current.current.playing) play(value);
  }, [cursor, play]);

  const updateRegion = useCallback((next: Region, jump = false) => {
    const now = current.current;
    if (!Number.isFinite(next.start) || !Number.isFinite(next.end) ||
        next.start < 0 || next.end > now.duration + .001 || next.end <= next.start) {
      setError("반복 구간의 시작과 끝을 확인하세요.");
      return false;
    }
    const valid = { start: next.start, end: Math.min(next.end, now.duration) };
    now.region = valid;
    setRegion(valid); setError("");
    if (jump) seek(valid.start);
    else if (now.playing && now.loop) play();
    return true;
  }, [play, seek]);

  const changeLoop = useCallback((enabled: boolean) => {
    current.current.loop = enabled;
    setLoop(enabled);
    if (current.current.playing) play();
  }, [play]);

  const load = useCallback(async (key: string, fresh: boolean) => {
    const id = ++waveGeneration.current;
    const shouldStop = current.current.playing;
    const wasPlaying = !fresh && shouldStop;
    const resumeAt = fresh ? 0 : current.current.position;
    markPlaying(false);
    if (shouldStop) dispatch(() => audioApi().audio_stop(), () => {});
    current.current.source = key;
    setSource(key); setPeaks([]); setError("");
    if (fresh) {
      current.current.duration = 0; setDuration(0);
      current.current.loop = false; setLoop(false);
      current.current.region = { start: 0, end: 0 };
      setRegion(current.current.region);
      cursor(0);
    }
    if (!wav) return;
    try {
      const wave = await audioApi().audio_wave(key);
      if (id !== waveGeneration.current) return;
      const now = current.current;
      now.duration = wave.duration;
      setDuration(wave.duration); setPeaks(wave.peaks);
      const regionEnd = now.region.end > 0 && !fresh ? Math.min(now.region.end, wave.duration) : wave.duration;
      const regionStart = fresh || now.region.start >= regionEnd ? 0 : now.region.start;
      now.region = { start: regionStart, end: regionEnd };
      setRegion(now.region); cursor(clamp(resumeAt, wave.duration));
      if (wasPlaying) play();
    } catch (err) {
      if (id === waveGeneration.current) { current.current.duration = 0; setDuration(0); setError(message(err)); }
    }
  }, [wav, cursor, dispatch, markPlaying, play]);

  useEffect(() => {
    void load("original", true);
    return () => { waveGeneration.current++; generation.current++; };
  }, [sessionKey, load]);

  const appliedSelection = useRef<Interval | null>(null);
  useEffect(() => {
    if (selection && appliedSelection.current !== selection && duration > 0 &&
        updateRegion({start: clamp(selection.start, duration), end: clamp(selection.end, duration)}, true)) {
      appliedSelection.current = selection;
    }
    if (!selection) appliedSelection.current = null;
  }, [selection, duration, updateRegion]);

  useEffect(() => {
    if (!playing) return;
    let active = true, reading = false;
    const poll = window.setInterval(async () => {
      if (reading || !active) return;
      const id = generation.current;
      reading = true;
      try {
        await chain.current;
        if (!active || id !== generation.current) return;
        const state = await audioApi().audio_status();
        if (active && id === generation.current) {
          cursor(state.position); markPlaying(state.playing); setError(state.error || "");
        }
      } catch (err) {
        if (active && id === generation.current) { markPlaying(false); setError(message(err)); }
      } finally { reading = false; }
    }, 90);
    return () => { active = false; window.clearInterval(poll); };
  }, [playing, cursor, markPlaying]);

  return { source, peaks, duration, position, playing, loop, region, error, play, halt, seek,
    changeLoop, updateRegion, selectSource: (key: string) => void load(key, false) };
}
