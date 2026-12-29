export default function Loading() {
  return (
    <main className="space-y-2" aria-busy="true" aria-live="polite">
      <p>Yükleniyor…</p>
      <div className="h-4 w-2/3 animate-pulse rounded bg-muted" />
      <div className="h-24 animate-pulse rounded bg-muted" />
    </main>
  );
}
