"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { StatePanel } from "@/components/state-panel";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, errorMessage } from "@/lib/api";
import { statusLabel, typeLabel } from "@/lib/copy";

type Summary = {
  id: string;
  application_type: string;
  status: string;
  missing_docs: boolean;
};

export function StudentHome() {
  const [rows, setRows] = useState<Summary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Summary[]>("/applications")
      .then(setRows)
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function createDraft() {
    if (busy) return;
    setBusy(true);
    try {
      const created = await api<{ id: string }>("/applications", {
        method: "POST",
        body: JSON.stringify({ application_type: "muafiyet" }),
      });
      window.location.href = `/student/applications/${created.id}`;
    } catch (err) {
      setError(errorMessage(err).text);
      setBusy(false);
    }
  }

  if (error) return <StatePanel kind="error" title="Başvurular yüklenemedi" detail={error} />;
  if (!rows) return <StatePanel kind="loading" title="Başvurular yükleniyor" />;

  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <h1 className="page-title">Başvurularım</h1>
          <p className="page-lead">Başvurularınızın durumunu buradan izleyin.</p>
        </div>
        <Button type="button" disabled={busy} onClick={() => void createDraft()}>
          Yeni başvuru
        </Button>
      </div>
      {rows.length === 0 ? (
        <StatePanel
          kind="empty"
          title="Henüz başvuru yok"
          detail="Yeni başvuru ile sihirbazı başlatın. Taslak otomatik kaydedilir."
        />
      ) : (
        <ul className="grid gap-3">
          {rows.map((row) => (
            <li key={row.id}>
              <Card>
                <CardHeader>
                  <CardTitle>{typeLabel(row.application_type)}</CardTitle>
                  <CardAction>
                    <Badge tone={statusTone(row.status)}>{statusLabel(row.status)}</Badge>
                  </CardAction>
                </CardHeader>
                <CardContent className="space-y-3">
                  {row.missing_docs ? (
                    <p
                      role="status"
                      className="rounded-lg border border-warning/20 bg-warning-muted px-3 py-2 text-sm text-warning"
                    >
                      Eksik evrak / elle kontrol uyarısı var. Başvuru durmaz.
                    </p>
                  ) : null}
                  <Button
                    render={<Link href={`/student/applications/${row.id}`} />}
                    variant="outline"
                  >
                    Durumu aç
                  </Button>
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
