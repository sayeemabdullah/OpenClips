import type { EngineMessage } from "./engine/protocol";

export type Moment = {
  start: number;
  end: number;
  label: string;
  score: number;
  thumb: string | null;
  selected: boolean;
};

export type AppState =
  | { screen: "empty" }
  | { screen: "scanning"; scanId: number; video: string; progress: number; moments: Moment[] }
  | {
      screen: "moments";
      video: string;
      moments: Moment[];
      exporting: null | { done: number; total: number };
    }
  | { screen: "error"; message: string; details: string };

export type Action =
  | { type: "start"; scanId: number; video: string }
  | { type: "engine"; scanId: number; msg: EngineMessage }
  | { type: "exit"; scanId: number; code: number; stderr: string }
  | { type: "cancel" }
  | { type: "toggle"; index: number }
  | { type: "exportStart"; total: number }
  | { type: "exportProgress"; done: number }
  | { type: "exportDone" }
  | { type: "reset" };

export const initialState: AppState = { screen: "empty" };

/** The engine's exit code in plain words. */
export function errorMessage(code: number): string {
  if (code === 2) return "This doesn't look like a Free Fire video.";
  if (code === 1) return "Can't read this file.";
  return "Something went wrong. Try again.";
}

export function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case "start":
      return { screen: "scanning", scanId: action.scanId, video: action.video, progress: 0, moments: [] };
    case "cancel":
    case "reset":
      return initialState;
    case "engine": {
      // Lines from a scan that was cancelled or replaced are ignored.
      if (state.screen !== "scanning" || state.scanId !== action.scanId) return state;
      const msg = action.msg;
      if (msg.type === "progress") return { ...state, progress: msg.value };
      if (msg.type === "moment") {
        const { start, end, label, score, thumb } = msg;
        return { ...state, moments: [...state.moments, { start, end, label, score, thumb, selected: true }] };
      }
      return state;
    }
    case "exit":
      if (state.screen !== "scanning" || state.scanId !== action.scanId) return state;
      if (action.code !== 0) {
        return { screen: "error", message: errorMessage(action.code), details: action.stderr };
      }
      return { screen: "moments", video: state.video, moments: state.moments, exporting: null };
    case "toggle":
      if (state.screen !== "moments" || state.exporting) return state;
      return {
        ...state,
        moments: state.moments.map((m, i) => (i === action.index ? { ...m, selected: !m.selected } : m)),
      };
    case "exportStart":
      if (state.screen !== "moments") return state;
      return { ...state, exporting: { done: 0, total: action.total } };
    case "exportProgress":
      if (state.screen !== "moments" || !state.exporting) return state;
      return { ...state, exporting: { ...state.exporting, done: action.done } };
    case "exportDone":
      if (state.screen !== "moments") return state;
      return { ...state, exporting: null };
  }
}
