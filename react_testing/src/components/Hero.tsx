/** Landing banner introducing the shop and its API source. */
export function Hero({ apiBaseUrl }: { apiBaseUrl: string }) {
  return (
    <section className="hero">
      <h1>Small-batch coffee, roasted weekly.</h1>
      <p>
        Order ahead and skip the line. Menu served from{" "}
        <code>{apiBaseUrl}</code>.
      </p>
    </section>
  );
}