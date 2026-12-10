// The engine talks in JSON lines (see engine/src/openclips/cli.py).

export type EngineMessage =
  | { type: "progress"; value: number }
  | {
      type: "moment";
      start: number;
      end: number;
      label: string;
      score: number;
      file: string | null;
      thumb: string | null;
    }
  | { type: "clip"; index: number; file: string }
  | { type: "done"; count: number };

const TYPES = new Set(["progress", "moment", "clip", "done"]);

/** One engine stdout line as a message, or null for anything else (blank lines, warnings). */
export function parseLine(line: string): EngineMessage | null {
  const text = line.trim();
  if (!text.startsWith("{")) return null;
  try {
    const msg = JSON.parse(text);
    return msg && TYPES.has(msg.type) ? (msg as EngineMessage) : null;
  } catch {
    return null;
  }
}

const LABELS: Record<string, string> = {
  kill: "Kill",
  "double-kill": "Double kill",
  "triple-kill": "Triple kill",
  "multi-kill": "Multi kill",
  death: "Eliminated",
  "kill-and-death": "Kill + eliminated",
};

/** The engine's label ("triple-kill") in plain words ("Triple kill"). */
export function labelText(label: string): string {
  if (LABELS[label]) return LABELS[label];
  const words = label.split("-").join(" ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** Seconds as m:ss. */
export function formatTime(seconds: number): string {
  const s = Math.floor(seconds);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
