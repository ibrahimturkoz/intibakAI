"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { api, errorMessage } from "@/lib/api";

type AuthConfig = {
  auth_mode: string;
  sso_ready: boolean;
  note: string;
};

type LoginResult = {
  status: string;
  role?: string;
  challenge_token?: string;
  setup_required?: boolean;
};

const DEMO_ROLES = [
  { role: "student", label: "Öğrenci" },
  { role: "commission_member", label: "Komisyon üyesi" },
  { role: "commission_chair", label: "Komisyon başkanı" },
  { role: "faculty_admin", label: "Fakülte yöneticisi" },
  { role: "system_admin", label: "Sistem yöneticisi" },
] as const;

export function LoginForm() {
  const router = useRouter();
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [challenge, setChallenge] = useState<string | null>(null);
  const [setupUri, setSetupUri] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<AuthConfig>("/auth/config")
      .then(setConfig)
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function afterLogin(role: string) {
    router.push("/kvkk");
    router.refresh();
    void role;
  }

  async function mockLogin(role: string) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ role: string }>("/auth/mock/login", {
        method: "POST",
        body: JSON.stringify({ role }),
      });
      await afterLogin(result.role);
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function localLogin(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api<LoginResult>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      if (result.status === "mfa_required" && result.challenge_token) {
        setChallenge(result.challenge_token);
        if (result.setup_required) {
          const setup = await api<{ otpauth_uri: string }>("/auth/mfa/totp/setup", {
            method: "POST",
            body: JSON.stringify({ challenge_token: result.challenge_token }),
          });
          setSetupUri(setup.otpauth_uri);
        }
        return;
      }
      await afterLogin(result.role ?? "student");
    } catch (err) {
      setError("Giriş bilgileri doğrulanamadı. Lütfen yeniden deneyin.");
      void err;
    } finally {
      setBusy(false);
    }
  }

  async function verifyMfa(event: FormEvent) {
    event.preventDefault();
    if (busy || !challenge) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api<LoginResult>("/auth/mfa/totp/verify", {
        method: "POST",
        body: JSON.stringify({ challenge_token: challenge, code }),
      });
      await afterLogin(result.role ?? "student");
    } catch (err) {
      setError("Doğrulama kodu kabul edilmedi.");
      void err;
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="page-title">Giriş</h1>
        <p className="page-lead">
          Pilot için kurumsal e-posta ve MFA kullanılır. Kurum SSO, Bilgi İşlem bilgisi gelince
          açılır.
        </p>
      </div>
      <Card>
        <CardContent className="space-y-4">
          {config ? (
            <p className="text-sm text-muted-foreground">{config.note}</p>
          ) : (
            <p>Yükleniyor…</p>
          )}
          {config?.auth_mode === "sso" ? (
            <p role="status">SSO henüz yapılandırılmadı. BT birimi OIDC bilgisi bekleniyor.</p>
          ) : null}
          {config?.auth_mode === "mock" ? (
            <div className="flex flex-col gap-2">
              <p className="text-sm">Geliştirme girişi (sentetik hesaplar):</p>
              {DEMO_ROLES.map((item) => (
                <Button
                  key={item.role}
                  type="button"
                  variant="outline"
                  disabled={busy}
                  onClick={() => void mockLogin(item.role)}
                >
                  {item.label} olarak gir
                </Button>
              ))}
            </div>
          ) : null}
          {config?.auth_mode === "local" && !challenge ? (
            <form className="space-y-3" onSubmit={(event) => void localLogin(event)}>
              <div>
                <label className="text-sm font-medium" htmlFor="email">
                  Kurumsal e-posta
                </label>
                <input
                  id="email"
                  className="mt-1 w-full rounded-lg border border-input bg-background p-2"
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium" htmlFor="password">
                  Parola
                </label>
                <input
                  id="password"
                  className="mt-1 w-full rounded-lg border border-input bg-background p-2"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
              </div>
              <Button type="submit" disabled={busy}>
                {busy ? "Giriş yapılıyor…" : "Giriş yap"}
              </Button>
            </form>
          ) : null}
          {challenge ? (
            <form className="space-y-3" onSubmit={(event) => void verifyMfa(event)}>
              {setupUri ? (
                <p className="break-all text-sm">
                  Doğrulayıcı uygulamasına ekleyin: <span>{setupUri}</span>
                </p>
              ) : null}
              <label className="text-sm font-medium" htmlFor="totp">
                MFA kodu
              </label>
              <input
                id="totp"
                className="mt-1 w-full rounded-lg border border-input bg-background p-2"
                inputMode="numeric"
                autoComplete="one-time-code"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                required
              />
              <Button type="submit" disabled={busy}>
                Doğrula
              </Button>
            </form>
          ) : null}
          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}
          <p className="text-xs text-muted-foreground">
            Oturum çerezi tarayıcı betikleri tarafından okunamaz.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
