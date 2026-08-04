import { useEffect, useState } from "react";

export type ScreenStatus = "connecting" | "open" | "closed";

/** One frame from the gateway's screen mirror stream. */
interface ScreenFrame {
  kind: string;
  /** Four bytes, one per 7-seg digit — see SevenSeg.tsx for the bit map. */
  digits?: number[];
}

export interface ScreenSocket {
  digits: number[] | null;
  status: ScreenStatus;
}

/**
 * Live WebSocket to /ws/screen with exponential-backoff reconnect
 * (1s doubling to 30s, reset on a successful open).
 */
export function useScreenSocket(): ScreenSocket {
  const [digits, setDigits] = useState<number[] | null>(null);
  const [status, setStatus] = useState<ScreenStatus>("connecting");

  useEffect(() => {
    let ws: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let backoff = 1000;

    const connect = () => {
      setStatus("connecting");
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      ws = new WebSocket(`${proto}//${location.host}/ws/screen`);
      ws.onopen = () => {
        backoff = 1000;
        setStatus("open");
      };
      ws.onmessage = (ev) => {
        try {
          const frame = JSON.parse(ev.data as string) as ScreenFrame;
          if (frame.kind === "seven_seg" && Array.isArray(frame.digits)) {
            setDigits(frame.digits);
          }
        } catch {
          /* non-JSON frame — ignore */
        }
      };
      ws.onclose = () => {
        setStatus("closed");
        timer = setTimeout(connect, backoff);
        backoff = Math.min(backoff * 2, 30000);
      };
    };

    connect();

    return () => {
      if (timer) clearTimeout(timer);
      if (ws) {
        // Null the handler BEFORE close(): otherwise onclose fires during
        // unmount and schedules a reconnect storm (atelier hardening).
        ws.onclose = null;
        ws.close();
      }
    };
  }, []);

  return { digits, status };
}
