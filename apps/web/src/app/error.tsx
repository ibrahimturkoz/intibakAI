"use client";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Bir hata oluştu</h1>
      <p className="text-sm text-muted-foreground">
        Sayfa yüklenemedi. Lütfen yeniden deneyin. Sorun sürerse destek kodunu paylaşın.
      </p>
      {error.digest ? (
        <p className="text-xs text-muted-foreground">Destek kodu: {error.digest}</p>
      ) : null}
      <button
        type="button"
        className="w-fit rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground"
        onClick={() => reset()}
      >
        Yeniden dene
      </button>
    </main>
  );
}
