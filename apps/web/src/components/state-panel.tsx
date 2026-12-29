type Kind = "loading" | "empty" | "error" | "success";

export function StatePanel({
  kind,
  title,
  detail,
  reference,
  action,
}: {
  kind: Kind;
  title: string;
  detail?: string;
  reference?: string;
  action?: React.ReactNode;
}) {
  const busy = kind === "loading";
  return (
    <section
      className="rounded-xl border border-border bg-card p-4"
      aria-busy={busy}
      aria-live={kind === "error" ? "assertive" : "polite"}
    >
      {busy ? (
        <div className="space-y-2" aria-hidden="true">
          <div className="h-4 w-2/3 animate-pulse rounded bg-muted" />
          <div className="h-4 w-1/2 animate-pulse rounded bg-muted" />
          <div className="h-20 animate-pulse rounded bg-muted" />
        </div>
      ) : null}
      <h2 className="text-base font-medium">{title}</h2>
      {detail ? <p className="mt-1 text-sm text-muted-foreground">{detail}</p> : null}
      {reference ? (
        <p className="mt-2 text-xs text-muted-foreground">Destek kodu: {reference}</p>
      ) : null}
      {action ? <div className="mt-3">{action}</div> : null}
    </section>
  );
}
