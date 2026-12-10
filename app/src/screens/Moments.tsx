import { type MouseEvent, useRef, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import { formatTime, labelText } from "../engine/protocol";
import type { Moment } from "../state";
import TitleBar from "../ui/TitleBar";

type Props = {
  name: string;
  video: string;
  moments: Moment[];
  exporting: null | { done: number; total: number };
  onToggle: (index: number) => void;
  onExport: () => void;
  onReset: () => void;
};

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
const isDeath = (label: string) => label === "death";

export default function Moments({ name, video, moments, exporting, onToggle, onExport, onReset }: Props) {
  const player = useRef<HTMLVideoElement>(null);
  const stopAt = useRef<number | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [duration, setDuration] = useState(0);
  const [now, setNow] = useState(0);
  const [playing, setPlaying] = useState(false);
  const ticked = moments.filter((m) => m.selected).length;

  const play = (i: number) => {
    const v = player.current;
    setActive(i);
    if (!v) return;
    stopAt.current = moments[i].end;
    v.currentTime = moments[i].start;
    void v.play().catch(() => {});
  };

  if (moments.length === 0) {
    return (
      <>
        <TitleBar title={name} />
        <section className="notice">
          <p className="notice-msg">No on-camera kills found in this video.</p>
          <button type="button" className="btn btn-primary" onClick={onReset}>
            New video
          </button>
        </section>
      </>
    );
  }

  const toggle = () => {
    const v = player.current;
    if (!v) return;
    stopAt.current = null;
    if (v.paused) void v.play().catch(() => {});
    else v.pause();
  };

  const seek = (e: MouseEvent<HTMLDivElement>) => {
    const v = player.current;
    if (!v || !duration) return;
    const box = e.currentTarget.getBoundingClientRect();
    stopAt.current = null;
    v.currentTime = ((e.clientX - box.left) / box.width) * duration;
  };

  const poster = moments[active ?? 0]?.thumb;
  const at = (t: number) => `${duration ? Math.min(100, (t / duration) * 100) : 0}%`;

  return (
    <>
      <TitleBar title={name} subtitle={`${plural(moments.length, "moment")} found`}>
        <button type="button" className="btn" onClick={onReset} disabled={!!exporting}>
          New video
        </button>
        {exporting ? (
          <span className="exporting">
            Exporting {exporting.done} of {exporting.total}…
          </span>
        ) : (
          <button type="button" className="btn btn-primary" onClick={onExport} disabled={ticked === 0}>
            Export {plural(ticked, "clip")}
          </button>
        )}
      </TitleBar>
      <section className="editor">
        <div className="stage">
          <video
            ref={player}
            className="player"
            src={convertFileSrc(video)}
            poster={poster ? convertFileSrc(poster) : undefined}
            preload="metadata"
            onClick={toggle}
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
            onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || 0)}
            onTimeUpdate={(e) => {
              const t = e.currentTarget.currentTime;
              setNow(t);
              if (stopAt.current !== null && t >= stopAt.current) {
                e.currentTarget.pause();
                stopAt.current = null;
              }
            }}
          />
        </div>

        <div className="timeline">
          <button type="button" className="btn-icon" onClick={toggle} aria-label={playing ? "Pause" : "Play"}>
            {playing ? (
              <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M4 2h3v12H4zM9 2h3v12H9z" fill="currentColor" /></svg>
            ) : (
              <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M4 2.5v11l9.5-5.5z" fill="currentColor" /></svg>
            )}
          </button>
          <span className="clock">
            {formatTime(now)} <span className="clock-total">/ {duration ? formatTime(duration) : "–:––"}</span>
          </span>
          <div className="track" onClick={seek}>
            {moments.map((m, i) => (
              <span
                key={`mark-${m.start}-${i}`}
                className={`mark${isDeath(m.label) ? " mark-death" : ""}${m.selected ? "" : " mark-off"}${active === i ? " mark-active" : ""}`}
                style={{ left: at(m.start), width: `max(4px, ${at(m.end - m.start)})` }}
                onClick={(e) => {
                  e.stopPropagation();
                  play(i);
                }}
              />
            ))}
            {duration > 0 && <span className="playhead" style={{ left: at(now) }} />}
          </div>
        </div>

        <ol className="strip">
          {moments.map((m, i) => (
            <li key={`${m.start}-${i}`} className={`card${m.selected ? "" : " card-off"}${active === i ? " card-active" : ""}`}>
              <button type="button" className="card-thumb" onClick={() => play(i)} aria-label={`Play ${formatTime(m.start)}`}>
                {m.thumb ? <img src={convertFileSrc(m.thumb)} alt="" /> : null}
                <span className="card-len">{Math.round(m.end - m.start)}s</span>
              </button>
              <label className="card-info">
                <input type="checkbox" checked={m.selected} disabled={!!exporting} onChange={() => onToggle(i)} />
                <span className={`tag${isDeath(m.label) ? " tag-death" : ""}`}>{labelText(m.label)}</span>
                <span className="card-time">{formatTime(m.start)}</span>
              </label>
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}
