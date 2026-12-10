import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { appCacheDir, join, videoDir } from "@tauri-apps/api/path";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { open } from "@tauri-apps/plugin-dialog";
import { revealItemInDir } from "@tauri-apps/plugin-opener";
import { type Running, runCut, runScan } from "./engine/runner";
import { initialState, reducer } from "./state";
import Empty from "./screens/Empty";
import ErrorView from "./screens/ErrorView";
import Moments from "./screens/Moments";
import Scanning from "./screens/Scanning";
import "./App.css";

const VIDEO_TYPES = ["mp4", "mov", "mkv"];

/** "/a/b/rookie-rumble-4.mp4" → "rookie-rumble-4" */
function videoStem(path: string): string {
  const name = path.split(/[\\/]/).pop() ?? path;
  return name.replace(/\.[^.]+$/, "");
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const scanId = useRef(0);
  const running = useRef<Running | null>(null);
  const [dragging, setDragging] = useState(false);

  const startScan = useCallback(async (video: string) => {
    const id = ++scanId.current;
    dispatch({ type: "start", scanId: id, video });
    try {
      const thumbs = await join(await appCacheDir(), "thumbs", String(id));
      const run = await runScan(video, thumbs, (msg) => dispatch({ type: "engine", scanId: id, msg }));
      running.current = run;
      const { code, stderr } = await run.exit;
      dispatch({ type: "exit", scanId: id, code, stderr });
    } catch (e) {
      dispatch({ type: "exit", scanId: id, code: -1, stderr: String(e) });
    }
  }, []);

  const chooseFile = useCallback(async () => {
    const picked = await open({ multiple: false, filters: [{ name: "Video", extensions: VIDEO_TYPES }] });
    if (typeof picked === "string") void startScan(picked);
  }, [startScan]);

  const cancel = useCallback(() => {
    void running.current?.cancel();
    running.current = null;
    dispatch({ type: "cancel" });
  }, []);

  // Drag and drop from Finder, only on the empty screen.
  const acceptDrops = state.screen === "empty";
  useEffect(() => {
    if (!acceptDrops) return;
    let unlisten: (() => void) | undefined;
    let gone = false;
    void getCurrentWebview()
      .onDragDropEvent((event) => {
        if (event.payload.type === "enter" || event.payload.type === "over") return setDragging(true);
        setDragging(false);
        if (event.payload.type !== "drop") return;
        const video = event.payload.paths.find((p) =>
          VIDEO_TYPES.includes(p.split(".").pop()?.toLowerCase() ?? ""),
        );
        if (video) void startScan(video);
      })
      .then((u) => {
        if (gone) u();
        else unlisten = u;
      });
    return () => {
      gone = true;
      unlisten?.();
    };
  }, [acceptDrops, startScan]);

  const exportClips = useCallback(async () => {
    if (state.screen !== "moments") return;
    const chosen = state.moments.filter((m) => m.selected);
    if (chosen.length === 0) return;
    const defaultPath = await join(await videoDir(), "OpenClips", videoStem(state.video));
    const out = await open({ directory: true, defaultPath, title: "Export clips to…" });
    if (typeof out !== "string") return;
    dispatch({ type: "exportStart", total: chosen.length });
    const files: string[] = [];
    try {
      const run = await runCut(
        state.video,
        out,
        chosen.map(({ start, end, label }) => ({ start, end, label })),
        (msg) => {
          if (msg.type !== "clip") return;
          files.push(msg.file);
          dispatch({ type: "exportProgress", done: files.length });
        },
      );
      await run.exit;
      if (files.length > 0) await revealItemInDir(await join(out, files[0]));
    } finally {
      dispatch({ type: "exportDone" });
    }
  }, [state]);

  return (
    <main className="shell">
      {state.screen === "empty" && <Empty onChoose={chooseFile} dragging={dragging} />}
      {state.screen === "scanning" && (
        <Scanning
          name={videoStem(state.video)}
          progress={state.progress}
          moments={state.moments}
          onCancel={cancel}
        />
      )}
      {state.screen === "moments" && (
        <Moments
          name={videoStem(state.video)}
          video={state.video}
          moments={state.moments}
          exporting={state.exporting}
          onToggle={(index) => dispatch({ type: "toggle", index })}
          onExport={exportClips}
          onReset={() => dispatch({ type: "reset" })}
        />
      )}
      {state.screen === "error" && (
        <ErrorView message={state.message} details={state.details} onReset={() => dispatch({ type: "reset" })} />
      )}
    </main>
  );
}
