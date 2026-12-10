export default function Empty({ onChoose }: { onChoose: () => void }) {
  return (
    <section className="drop">
      <div className="drop-frame">
        <p className="drop-title">Drop a Free Fire video here</p>
        <p className="drop-sub">mp4 · mov · mkv — it never leaves your Mac</p>
        <button type="button" className="btn btn-primary" onClick={onChoose}>
          Choose file
        </button>
      </div>
    </section>
  );
}
