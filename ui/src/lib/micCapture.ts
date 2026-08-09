/**
 * Module-singleton mic capture — survives route changes.
 *
 * The observation stream must outlive the Observe page (the operator
 * watches the Deluge mirror while sharing the room mic), so the
 * getUserMedia + WS + downsample pipeline lives here, not in a
 * component. Only stopCapture() (the Stop button) or tab close ends it.
 *
 * Music-safe constraints: echo cancellation / noise suppression / AGC
 * disabled — those filters eat drums.
 */

const TARGET_RATE = 16000;

type Listener = (level: number, capturing: boolean) => void;

let stopFn: (() => void) | null = null;
let currentLevel = 0;
const listeners = new Set<Listener>();

function notify(): void {
  for (const fn of listeners) fn(currentLevel, stopFn !== null);
}

export function isCapturing(): boolean {
  return stopFn !== null;
}

export function subscribe(fn: Listener): () => void {
  listeners.add(fn);
  fn(currentLevel, stopFn !== null);
  return () => listeners.delete(fn);
}

export function stopCapture(): void {
  stopFn?.();
}

export async function startCapture(): Promise<void> {
  if (stopFn) return;
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: false,
      noiseSuppression: false,
      autoGainControl: false,
    },
  });
  const ws = new WebSocket(
    `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/observe`,
  );
  ws.onopen = () => ws.send(JSON.stringify({ sample_rate: TARGET_RATE }));
  const ctx = new AudioContext();
  const source = ctx.createMediaStreamSource(stream);

  // AudioWorklet, not ScriptProcessor: the worklet runs on the audio
  // thread, so capture keeps flowing when the tab is backgrounded (the
  // operator types elsewhere while the room streams). It posts raw
  // 128-sample quanta; accumulation/downsample/send stay here.
  const workletSrc = `
    class CaptureTap extends AudioWorkletProcessor {
      process(inputs) {
        const ch = inputs[0] && inputs[0][0];
        if (ch) this.port.postMessage(ch.slice(0));
        return true;
      }
    }
    registerProcessor("capture-tap", CaptureTap);
  `;
  const moduleUrl = URL.createObjectURL(
    new Blob([workletSrc], { type: "application/javascript" }),
  );
  await ctx.audioWorklet.addModule(moduleUrl);
  URL.revokeObjectURL(moduleUrl);
  const tap = new AudioWorkletNode(ctx, "capture-tap", {
    numberOfOutputs: 0,
  });

  const ratio = ctx.sampleRate / TARGET_RATE;
  let pending: Float32Array[] = [];
  let pendingSamples = 0;
  let frame = 0;
  tap.port.onmessage = (e: MessageEvent<Float32Array>) => {
    pending.push(e.data);
    pendingSamples += e.data.length;
    if (pendingSamples < 4096) return;
    const input = new Float32Array(pendingSamples);
    let off = 0;
    for (const quantum of pending) {
      input.set(quantum, off);
      off += quantum.length;
    }
    pending = [];
    pendingSamples = 0;
    if (frame++ % 4 === 0) {
      let acc = 0;
      for (let i = 0; i < input.length; i += 16) acc += input[i] * input[i];
      currentLevel = Math.sqrt(acc / (input.length / 16));
      notify();
    }
    const out = new Int16Array(Math.floor(input.length / ratio));
    for (let i = 0; i < out.length; i++) {
      const s = input[Math.floor(i * ratio)];
      out[i] = Math.max(-32768, Math.min(32767, Math.round(s * 32767)));
    }
    if (ws.readyState === WebSocket.OPEN) ws.send(out.buffer);
  };
  source.connect(tap);
  // If the socket dies underneath us (gateway restart), stop cleanly so
  // the UI reflects reality instead of streaming into the void.
  ws.onclose = () => stopFn?.();
  stopFn = () => {
    stopFn = null;
    tap.port.onmessage = null;
    tap.disconnect();
    source.disconnect();
    void ctx.close();
    stream.getTracks().forEach((t) => t.stop());
    ws.onclose = null;
    ws.close();
    currentLevel = 0;
    notify();
  };
  notify();
}
