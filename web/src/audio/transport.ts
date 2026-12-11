//20261210_kpopmodder: 웹은 사용자가 선택한 소스 키와 재생 시각만 네이티브 장치에 전달한다.
export type DeviceState = { position: number; playing: boolean; error?: string };
export type Waveform = { duration: number; peaks: number[] };

interface AudioBridge {
  audio_wave(source: string): Promise<Waveform>;
  audio_play(source: string, start: number, end: number, loopStart: number | null): Promise<DeviceState>;
  audio_status(): Promise<DeviceState>;
  audio_stop(): Promise<DeviceState>;
}

export function audioApi(): AudioBridge {
  return (window as unknown as { pywebview: { api: AudioBridge } }).pywebview.api;
}

export function clock(seconds: number, precise = false): string {
  const bounded = Math.max(0, Math.floor(seconds * 100 + 1e-6));
  const minutes = String(Math.floor(bounded / 6000)).padStart(2, "0");
  const whole = String(Math.floor(bounded / 100) % 60).padStart(2, "0");
  return precise ? `${minutes}:${whole}.${String(bounded % 100).padStart(2, "0")}` : `${minutes}:${whole}`;
}
