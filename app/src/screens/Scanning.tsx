import { convertFileSrc } from "@tauri-apps/api/core";
import { labelText } from "../engine/protocol";
import type { Moment } from "../state";
import TitleBar from "../ui/TitleBar";

type Props = { name: string; progress: number; moments: Moment[]; onCancel: () => void };

export default function Scanning({ name, progress, moments, onCancel }: Props) {
  const pct = Math.round(progress * 100);
  const found = moments.length;
  return (
    <>
      <TitleBar title={name}>
        <button type="button" className="btn" onClick={onCancel}>
          Cancel
        </button>
      </TitleBar>
      <section className="scan">
        <p className="scan-label">Scanning… {pct}%</p>
        <div className="bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
          <div className="bar-fill" style={{ width: `${pct}%` }} />
        </div>
        <p className="scan-found">
          {found === 0 ? "Looking for kills on camera" : `${found} ${found === 1 ? "moment" : "moments"} so far`}
        </p>
        {found > 0 && (
          <ul className="scan-thumbs">
            {moments.map((m, i) => (
              <li key={`${m.start}-${i}`} title={labelText(m.label)}>
                {m.thumb && <img src={convertFileSrc(m.thumb)} alt="" />}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
