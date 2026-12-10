type Props = { message: string; details: string; onReset: () => void };

export default function ErrorView({ message, details, onReset }: Props) {
  return (
    <section className="error">
      <p className="error-msg">{message}</p>
      {details && (
        <details className="error-details">
          <summary>Details</summary>
          <pre>{details}</pre>
        </details>
      )}
      <button type="button" className="btn btn-primary" onClick={onReset}>
        New video
      </button>
    </section>
  );
}
