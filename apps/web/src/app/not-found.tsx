export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-svh max-w-2xl flex-col justify-center gap-3 p-6">
      <h1 className="text-xl font-semibold">Sayfa bulunamadı</h1>
      <p className="text-muted-foreground text-sm">Aradığınız sayfa yok veya taşınmış olabilir.</p>
    </main>
  );
}
