//20261210_kpopmodder: 네이티브 파일 대화상자와 비동기 채보 작업의 스냅샷 순서를 보장한다.
import { useCallback, useEffect, useRef, useState } from "react";
import type { DesktopApi, Snapshot } from "../types";

const initial: Snapshot = {
  svp: "", wav: "", output: "", phase: "idle", progress: 0, message: "",
  jobId: "", result: null,
};

function api(): DesktopApi | undefined {
  return (window as Window & { pywebview?: { api?: DesktopApi } }).pywebview?.api;
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export function useDesktop() {
  const [state, setState] = useState(initial);
  const [connected, setConnected] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const last = useRef<Snapshot | null>(null);
  const epoch = useRef(0);
  const busy = useRef(false);
  const mounted = useRef(true);

  const accept = useCallback((snapshot: Snapshot) => {
    last.current = snapshot;
    setState(snapshot);
    setConnected(true);
  }, []);

  useEffect(() => {
    let live = true;
    let reading = false;
    mounted.current = true;
    const poll = async () => {
      const bridge = api();
      const phase = last.current?.phase;
      if (!bridge || reading || busy.current || (phase && phase !== "running" && phase !== "cancelling")) return;
      reading = true;
      const generation = epoch.current;
      try {
        const snapshot = await bridge.snapshot();
        if (live && generation === epoch.current) {
          accept(snapshot);
          setError("");
        }
      } catch (cause) {
        if (live && generation === epoch.current) setError(messageOf(cause));
      } finally {
        reading = false;
      }
    };
    // 지연된 브리지 초기화와 진행률만 폴링한다. 완료된 결과 표는 재생할 때 재생성하지 않는다.
    void poll();
    const timer = window.setInterval(poll, 500);
    window.addEventListener("pywebviewready", poll);
    return () => {
      live = false;
      mounted.current = false;
      window.clearInterval(timer);
      window.removeEventListener("pywebviewready", poll);
    };
  }, [accept]);

  const act = useCallback(async (operation: (bridge: DesktopApi) => Promise<Snapshot>) => {
    const bridge = api();
    if (!bridge || busy.current) return;
    busy.current = true;
    epoch.current += 1;
    setPending(true);
    setError("");
    try {
      const snapshot = await operation(bridge);
      if (mounted.current) accept(snapshot);
    } catch (cause) {
      if (mounted.current) setError(messageOf(cause));
    } finally {
      busy.current = false;
      if (mounted.current) setPending(false);
    }
  }, [accept]);
  return { state, connected, pending, error, act };
}
