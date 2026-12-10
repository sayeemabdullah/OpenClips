import { useRef } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import { formatTime, labelText } from "../engine/protocol";
import type { Moment } from "../state";

type Props = {
  name: string;
  video: string;
  moments: Moment[];
  exporting: null | { done: number; total: number };
  onToggle: (index: number) => void;
  onExport: () => void;
  onReset: () => void;
};

export default function Moments({ name, video, moments, exporting, onToggle, onExport, onReset }: Props) {
  const player = useRef<HTMLVideoElement>(null);
  const stopAt = useRef<number | null>(null);
  const ticked = moments.filter((m) => m.selected).length;

  const play = (m: Moment) => {
    const v = player.current;
    if (!v) return;
    stopAt.current = m.end;
    v.currentTime = m.start;
    void v.play().catch(() => {});
  };

  if (moments.length === 0) {
    return (
      <section className="error">
        <p className="error-msg">No on-camera kills found in this video.</p>
        <button type="button" className="btn btn-primary" onClick={onReset}>
          New video
        </button>
      </section>
    );
  }

  return (
    <section className="moments">
      <h1 className="moments-head">
        {name} · {moments.length} found
      </h1>
      <div className="moments-body">
        <ol className="list">
          {moments.map((m, i) => (
            <li key={`${m.start}-${i}`} className={m.selected ? "row" : "row row-off"}>
              <label className="row-pick">
                <input type="checkbox" checked={m.selected} disabled={!!exporting} onChange={() => onToggle(i)} />
                <span className="sr-only">Keep {labelText(m.label)} at {formatTime(m.start)}</span>
              </label>
              {m.thumb ? <img className="thumb" src={convertFileSrc(m.thumb)} alt="" /> : <div className="thumb" />}
              <div className="row-text">
                <span className="row-label">{labelText(m.label)}</span>
                <span className="row-meta">
                  <span className="row-time">{formatTime(m.start)}</span> · {Math.round(m.end - m.start)}s
                </span>
              </div>
              <button type="button" className="btn-play" aria-label={`Play ${formatTime(m.start)}`} onClick={() => play(m)}>
                ▶
              </button>
            </li>
          ))}
        </ol>
        <video
          ref={player}
          className="player"
          src={convertFileSrc(video)}
          controls
          preload="metadata"
          onTimeUpdate={(e) => {
            if (stopAt.current !== null && e.currentTarget.currentTime >= stopAt.current) {
              e.currentTarget.pause();
              stopAt.current = null;
            }
          }}
        />
      </div>
      <footer className="actions">
        <button type="button" className="btn btn-ghost" onClick={onReset} disabled={!!exporting}>
          New video
        </button>
        {exporting ? (
          <span className="exporting">
            Exporting {exporting.done} of {exporting.total}…
          </span>
        ) : (
          <button type="button" className="btn btn-primary" onClick={onExport} disabled={ticked === 0}>
            Export {ticked} →
          </button>
        )}
      </footer>
    </section>
  );
}
