import TitleBar from "../ui/TitleBar";

type Props = { message: string; details: string; onReset: () => void };

export default function ErrorView({ message, details, onReset }: Props) {
  return (
    <>
      <TitleBar title="OpenClips" />
      <section className="notice">
        <p className="notice-msg">{message}</p>
        {details && (
          <details className="notice-details">
            <summary>Details</summary>
            <pre>{details}</pre>
          </details>
        )}
        <button type="button" className="btn btn-primary" onClick={onReset}>
          New video
        </button>
      </section>
    </>
  );
}
