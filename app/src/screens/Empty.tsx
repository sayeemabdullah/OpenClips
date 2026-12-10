import TitleBar from "../ui/TitleBar";

export default function Empty({ onChoose, dragging }: { onChoose: () => void; dragging: boolean }) {
  return (
    <>
      <TitleBar title="OpenClips" />
      <section className={dragging ? "drop drop-active" : "drop"}>
        <p className="drop-title">Drop a Free Fire video here</p>
        <p className="drop-sub">MP4, MOV or MKV. Nothing is uploaded.</p>
        <button type="button" className="btn btn-primary" onClick={onChoose}>
          Choose file
        </button>
      </section>
    </>
  );
}
