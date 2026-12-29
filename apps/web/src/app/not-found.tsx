import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex flex-col gap-3">
      <h1 className="text-xl font-semibold">Sayfa bulunamadı</h1>
      <p className="text-sm text-muted-foreground">Aradığınız sayfa yok veya taşınmış olabilir.</p>
      <Link className="text-sm underline" href="/">
        Ana sayfaya dön
      </Link>
    </main>
  );
}
