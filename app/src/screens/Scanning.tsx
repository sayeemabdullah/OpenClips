type Props = { name: string; progress: number; found: number; onCancel: () => void };

export default function Scanning({ name, progress, found, onCancel }: Props) {
  const pct = Math.round(progress * 100);
  return (
    <section className="scan">
      <p className="scan-name">{name}</p>
      <p className="scan-pct">Scanning… {pct}%</p>
      <div className="bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
        <div className="bar-fill" style={{ width: `${pct}%` }} />
      </div>
      <p className="scan-found">{found > 0 ? `${found} so far` : "Looking for kills on camera"}</p>
      <button type="button" className="btn btn-ghost" onClick={onCancel}>
        Cancel
      </button>
    </section>
  );
}
