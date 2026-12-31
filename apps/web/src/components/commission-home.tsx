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

export function CommissionHome() {
  const [rows, setRows] = useState<Summary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Summary[]>("/commission/applications")
      .then(setRows)
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  if (error) return <StatePanel kind="error" title="Liste yüklenemedi" detail={error} />;
  if (!rows) return <StatePanel kind="loading" title="Bekleyen başvurular yükleniyor" />;

  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="space-y-1">
        <h1 className="page-title">Bekleyen başvurular</h1>
        <p className="page-lead">İnceleme bekleyen başvuruları buradan açın.</p>
      </div>
      {rows.length === 0 ? (
        <StatePanel
          kind="empty"
          title="İncelenecek başvuru yok"
          detail="Yeni gönderimler burada görünür."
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
                <CardContent>
                  {row.missing_docs ? (
                    <p className="mb-2 text-sm">Eksik evrak / elle kontrol</p>
                  ) : null}
                  <Button render={<Link href={`/commission/applications/${row.id}`} />}>
                    İncele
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
