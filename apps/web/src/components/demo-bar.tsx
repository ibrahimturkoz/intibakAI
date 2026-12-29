"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { api, errorMessage } from "@/lib/api";
import { ADVISORY_NOTICE } from "@/lib/copy";
import { homeForRole } from "@/lib/roles";

const ROLES = [
  { role: "student", label: "Öğrenci" },
  { role: "commission_chair", label: "Komisyon" },
  { role: "system_admin", label: "Yönetici" },
] as const;

export function DemoBar({ currentRole }: { currentRole: string | null }) {
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function switchTo(role: string) {
    if (pending) return;
    setPending(role);
    setError(null);
    try {
      if (currentRole) {
        await api("/auth/mock/logout", { method: "POST" }).catch(() => undefined);
      }
      const result = await api<{ role: string }>("/auth/mock/login", {
        method: "POST",
        body: JSON.stringify({ role }),
      });
      // A full load drops any client state left from the previous role.
      window.location.assign(homeForRole(result.role));
    } catch (err) {
      setError(errorMessage(err).text);
      setPending(null);
    }
  }

  return (
    <aside aria-label="Demo modu" className="border-b border-border bg-muted text-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-2 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm">
          <strong>Demo – sentetik veri.</strong> Tüm başvurular örnektir; gerçek öğrenci verisi
          yoktur. <strong>{ADVISORY_NOTICE}.</strong>
        </p>
        <div role="group" aria-label="Demo rolü" className="flex flex-wrap gap-2">
          {ROLES.map((item) => (
            <Button
              key={item.role}
              type="button"
              size="sm"
              variant={currentRole === item.role ? "default" : "outline"}
              aria-pressed={currentRole === item.role}
              disabled={pending !== null}
              onClick={() => void switchTo(item.role)}
            >
              {pending === item.role ? "Geçiliyor…" : item.label}
            </Button>
          ))}
        </div>
      </div>
      {error ? (
        <p role="alert" className="mx-auto max-w-6xl px-4 pb-2 text-sm text-destructive">
          {error}
        </p>
      ) : null}
    </aside>
  );
}
