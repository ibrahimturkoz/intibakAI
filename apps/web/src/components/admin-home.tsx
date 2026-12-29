"use client";

import { FormEvent, useEffect, useState } from "react";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, errorMessage } from "@/lib/api";

type UserRow = { id: string; email: string | null; role: string; display_name: string };
type Rules = { yaml_version: string; stored: { code: string; version: number; title: string }[] };
type Audit = { id: string; created_at: string; action: string; resource_type: string };
type Health = {
  status: string;
  auth_mode: string;
  llm_provider: string;
  smtp_configured: boolean;
  synthetic_ui: boolean;
};

const ROLES = ["student", "commission_member", "commission_chair", "faculty_admin", "system_admin"];

export function AdminHome() {
  const [users, setUsers] = useState<UserRow[] | null>(null);
  const [rules, setRules] = useState<Rules | null>(null);
  const [audit, setAudit] = useState<Audit[] | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [roleUser, setRoleUser] = useState("");
  const [role, setRole] = useState("student");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([
      api<UserRow[]>("/admin/users").catch(() => [] as UserRow[]),
      api<Rules>("/admin/rules"),
      api<Audit[]>("/admin/audit-logs"),
      api<Health>("/admin/health"),
    ])
      .then(([nextUsers, nextRules, nextAudit, nextHealth]) => {
        setUsers(nextUsers);
        setRules(nextRules);
        setAudit(nextAudit);
        setHealth(nextHealth);
      })
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function assign(event: FormEvent) {
    event.preventDefault();
    if (busy || !roleUser) return;
    setBusy(true);
    try {
      await api(`/admin/users/${roleUser}/role`, {
        method: "PUT",
        body: JSON.stringify({ role }),
      });
      setUsers(await api<UserRow[]>("/admin/users"));
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  if (error && !health)
    return <StatePanel kind="error" title="Yönetim yüklenemedi" detail={error} />;
  if (!health || !rules || !audit) return <StatePanel kind="loading" title="Yönetim yükleniyor" />;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Yönetim</h1>
      <Card>
        <CardHeader>
          <CardTitle>Sistem sağlığı</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          <p>Durum: {health.status}</p>
          <p>Kimlik: {health.auth_mode}</p>
          <p>Model yolu: {health.llm_provider}</p>
          <p>
            SMTP: {health.smtp_configured ? "tanımlı" : "boş — uygulama içi bildirim kullanılır"}
          </p>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Kullanıcı ve rol</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {!users || users.length === 0 ? (
            <StatePanel
              kind="empty"
              title="Kullanıcı listesi yok"
              detail="Rol atama yalnız sistem yöneticisindedir."
            />
          ) : (
            <ul className="text-sm">
              {users.map((user) => (
                <li key={user.id}>
                  {user.display_name || user.email} · {user.role}
                </li>
              ))}
            </ul>
          )}
          {users && users.length > 0 ? (
            <form
              className="flex flex-col gap-2 sm:flex-row"
              onSubmit={(event) => void assign(event)}
            >
              <label className="sr-only" htmlFor="role-user">
                Kullanıcı
              </label>
              <select
                id="role-user"
                className="rounded-lg border border-input bg-background p-2 text-sm"
                value={roleUser}
                onChange={(event) => setRoleUser(event.target.value)}
              >
                <option value="">Kullanıcı seçin</option>
                {users.map((user) => (
                  <option key={user.id} value={user.id}>
                    {user.email}
                  </option>
                ))}
              </select>
              <select
                className="rounded-lg border border-input bg-background p-2 text-sm"
                value={role}
                onChange={(event) => setRole(event.target.value)}
                aria-label="Yeni rol"
              >
                {ROLES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
              <Button type="submit" disabled={busy}>
                Rolü kaydet
              </Button>
            </form>
          ) : null}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Kural sürümleri</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          <p>YAML sürümü: {rules.yaml_version}</p>
          <ul>
            {rules.stored.map((row) => (
              <li key={`${row.code}-${row.version}`}>
                {row.code} v{row.version} — {row.title}
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Denetim kayıtları</CardTitle>
        </CardHeader>
        <CardContent>
          {audit.length === 0 ? (
            <StatePanel kind="empty" title="Kayıt yok" />
          ) : (
            <ul className="text-sm">
              {audit.map((row) => (
                <li key={row.id}>
                  {row.created_at} · {row.action} · {row.resource_type}
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
