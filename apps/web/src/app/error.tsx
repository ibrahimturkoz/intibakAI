"use client";

export default function Error({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="mx-auto flex min-h-svh max-w-2xl flex-col justify-center gap-4 p-6">
      <h1 className="text-xl font-semibold">Bir hata oluştu</h1>
      <p className="text-muted-foreground text-sm">Sayfa yüklenemedi. Lütfen yeniden deneyin.</p>
      <button
        type="button"
        className="bg-primary text-primary-foreground w-fit rounded-lg px-3 py-2 text-sm"
        onClick={() => reset()}
      >
        Yeniden dene
      </button>
    </main>
  );
}
