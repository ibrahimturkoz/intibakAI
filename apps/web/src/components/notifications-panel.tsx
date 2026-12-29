"use client";

import { useEffect, useState } from "react";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { api, errorMessage } from "@/lib/api";

type Note = {
  id: string;
  title: string;
  body: string;
  read_at: string | null;
};

export function NotificationsPanel() {
  const [rows, setRows] = useState<Note[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setRows(await api<Note[]>("/notifications"));
  }

  useEffect(() => {
    load().catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function mark(id: string) {
    await api(`/notifications/${id}/read`, { method: "POST" });
    await load();
  }

  if (error) return <StatePanel kind="error" title="Bildirimler yüklenemedi" detail={error} />;
  if (!rows) return <StatePanel kind="loading" title="Bildirimler yükleniyor" />;
  if (rows.length === 0) {
    return (
      <StatePanel
        kind="empty"
        title="Bildirim yok"
        detail="Uygulama içi bildirimler burada görünür. E-posta, kurum SMTP gelene kadar zorunlu değildir."
      />
    );
  }
  return (
    <div className="space-y-3">
      <h1 className="text-xl font-semibold">Bildirimler</h1>
      <ul className="space-y-2">
        {rows.map((row) => (
          <li key={row.id} className="rounded-lg border border-border p-3">
            <p className="font-medium">{row.title}</p>
            <p className="text-sm text-muted-foreground">{row.body}</p>
            {!row.read_at ? (
              <Button type="button" size="sm" variant="outline" onClick={() => void mark(row.id)}>
                Okundu işaretle
              </Button>
            ) : (
              <p className="text-xs">Okundu</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
