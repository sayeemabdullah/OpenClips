// Design preview: every screen with sample data, in a plain browser (no Tauri).
// Run: npm run preview:design, open /preview.html?s=empty|drag|scanning|moments|none|error
import type { ReactElement } from "react";
import { createRoot } from "react-dom/client";
import Empty from "./screens/Empty";
import ErrorView from "./screens/ErrorView";
import Moments from "./screens/Moments";
import Scanning from "./screens/Scanning";
import type { Moment } from "./state";
import "./App.css";

const data = import.meta.env.VITE_PREVIEW_DATA as string;
const video = import.meta.env.VITE_PREVIEW_VIDEO as string;
const moments: Moment[] = [
  { start: 680, end: 689, label: "triple-kill", score: 15.6, thumb: `${data}/680.jpg`, selected: true },
  { start: 558, end: 567, label: "double-kill", score: 10.4, thumb: `${data}/558.jpg`, selected: true },
  { start: 489, end: 498, label: "kill", score: 5.5, thumb: `${data}/489.jpg`, selected: false },
  { start: 639, end: 648, label: "death", score: 2.1, thumb: `${data}/639.jpg`, selected: true },
];
const noop = () => {};
const screens: Record<string, ReactElement> = {
  empty: <Empty onChoose={noop} dragging={false} />,
  drag: <Empty onChoose={noop} dragging />,
  scanning: <Scanning name="OaHaOdCxDXw" progress={0.62} moments={moments.slice(0, 2)} onCancel={noop} />,
  moments: (
    <Moments name="OaHaOdCxDXw" video={video} moments={moments} exporting={null}
      onToggle={noop} onExport={noop} onReset={noop} />
  ),
  none: <Moments name="OaHaOdCxDXw" video={video} moments={[]} exporting={null} onToggle={noop} onExport={noop} onReset={noop} />,
  error: <ErrorView message="This doesn't look like a Free Fire video." details="No Free Fire HUD found in this video." onReset={noop} />,
};
const params = new URLSearchParams(location.search);
const s = params.get("s") ?? "empty";
const app = <main className="shell">{screens[s]}</main>;

// ?frame=1 draws a Mac window around the app, for README screenshots.
const dot = (c: string) => <span style={{ width: 12, height: 12, borderRadius: 6, background: c }} />;
const framed = (
  <div style={{ height: "100vh", display: "grid", placeItems: "center", background: "radial-gradient(120% 120% at 20% 0%, #3a2a12 0%, #17120c 45%, #0c0c0c 100%)" }}>
    <div style={{ position: "relative", width: 1100, height: 720, borderRadius: 12, overflow: "hidden", boxShadow: "0 30px 80px #000c, 0 0 0 1px #ffffff1f" }}>
      <div style={{ position: "absolute", top: 20, left: 20, display: "flex", gap: 8, zIndex: 2 }}>
        {dot("#ff5f57")}{dot("#febc2e")}{dot("#28c840")}
      </div>
      {app}
    </div>
  </div>
);
createRoot(document.getElementById("root")!).render(params.get("frame") ? framed : app);
