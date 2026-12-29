"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
    <div className="space-y-4">
      <AiDisclaimer />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">Başvurularım</h1>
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
                  <CardTitle>
                    {typeLabel(row.application_type)} · {statusLabel(row.status)}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {row.missing_docs ? (
                    <p className="text-sm">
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
