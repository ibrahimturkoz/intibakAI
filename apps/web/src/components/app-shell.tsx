import Link from "next/link";
import { DemoBar } from "@/components/demo-bar";
import { FeedbackForm } from "@/components/feedback-form";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { LogoutButton } from "@/components/logout-button";
import type { SessionUser } from "@/lib/roles";

export function AppShell({
  user,
  demo = false,
  children,
}: {
  user: SessionUser | null;
  demo?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-svh bg-background text-foreground">
      <a className="skip-link" href="#icerik">
        İçeriğe geç
      </a>
      {demo ? <DemoBar currentRole={user?.role ?? null} /> : null}
      <header className="border-b border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-lg font-semibold">İntibakAI</p>
            <p className="text-sm text-muted-foreground">BARÜ ders denklik karar destek</p>
          </div>
          <nav aria-label="Ana menü" className="flex flex-wrap items-center gap-2">
            <Button render={<Link href="/help" />} variant="ghost" size="sm">
              Yardım / SSS
            </Button>
            {user ? (
              <>
                {user.role === "student" ? (
                  <Button render={<Link href="/student" />} variant="ghost" size="sm">
                    Başvurularım
                  </Button>
                ) : null}
                {user.role.startsWith("commission") ? (
                  <Button render={<Link href="/commission" />} variant="ghost" size="sm">
                    Komisyon
                  </Button>
                ) : null}
                {user.role === "faculty_admin" || user.role === "system_admin" ? (
                  <Button render={<Link href="/admin" />} variant="ghost" size="sm">
                    Yönetim
                  </Button>
                ) : null}
                <Button render={<Link href="/notifications" />} variant="ghost" size="sm">
                  Bildirimler
                </Button>
                <LogoutButton />
              </>
            ) : (
              <Button render={<Link href="/login" />} size="sm">
                Giriş
              </Button>
            )}
            <ThemeToggle />
          </nav>
        </div>
      </header>
      <main id="icerik" className="mx-auto flex max-w-6xl flex-col gap-4 p-4">
        {children}
      </main>
      <footer className="mx-auto flex max-w-6xl flex-col gap-3 p-4 text-sm text-muted-foreground">
        <p>
          Geliştirme arayüzü sentetik veri kullanır. Gerçek kimlikli belge yalnız BARÜ ortamında
          işlenir.
        </p>
        {user ? <FeedbackForm page="shell" /> : null}
      </footer>
    </div>
  );
}
