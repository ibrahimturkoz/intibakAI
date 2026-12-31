"use client";

import { useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { api, downloadFile, errorMessage } from "@/lib/api";

type ReportRow = {
  id: string;
  version: number;
  status: string;
  content_sha256: string | null;
  copy_scope: string;
};

const STATUS_LABEL: Record<string, string> = {
  pending: "hazırlanıyor",
  ready: "hazır",
  superseded: "iptal",
  failed: "başarısız",
};

export function ReportPanel({
  applicationId,
  canGenerate,
  decided,
}: {
  applicationId: string;
  canGenerate: boolean;
  decided: boolean;
}) {
  const [report, setReport] = useState<ReportRow | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(decided);

  useEffect(() => {
    if (!decided) {
      setLoading(false);
      return;
    }
    setLoading(true);
    api<ReportRow[]>(`/applications/${applicationId}/reports`)
      .then((rows) => {
        const ready = rows.find((row) => row.status === "ready") ?? rows[0] ?? null;
        setReport(ready);
      })
      .catch((err: unknown) => setError(errorMessage(err).text))
      .finally(() => setLoading(false));
  }, [applicationId, decided]);

  async function generate() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const created = await api<ReportRow>(`/commission/applications/${applicationId}/reports`, {
        method: "POST",
      });
      setReport(created);
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function download(kind: "pdf" | "xlsx") {
    if (!report || busy) return;
    setBusy(true);
    setError(null);
    try {
      await downloadFile(
        `/reports/${report.id}/${kind}`,
        `intibak-rapor-v${report.version}.${kind}`,
      );
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Karar destek raporu</CardTitle>
        <CardDescription>
          Raporda AI önerisi ile komisyon kararı ayrı sütunlarda durur. Öneri karar gibi yazılmaz.
          Örnekler sentetiktir.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <AiDisclaimer />
        {!decided ? (
          <StatePanel
            kind="empty"
            title="Rapor için komisyon kapanışı gerekli"
            detail="İnceleme kapatılmadan rapor üretilmez."
          />
        ) : null}
        {decided && loading ? <StatePanel kind="loading" title="Rapor durumu yükleniyor" /> : null}
        {canGenerate && decided ? (
          <Button type="button" disabled={busy || loading} onClick={() => void generate()}>
            {busy ? "Rapor hazırlanıyor…" : "Rapor üret"}
          </Button>
        ) : null}
        {decided && !loading && !report ? (
          <StatePanel
            kind="empty"
            title="Rapor henüz üretilmedi"
            detail="Komisyon kapanışından sonra sistem kopyası üretilebilir."
          />
        ) : null}
        {report ? (
          <div className="space-y-3 rounded-lg border border-border bg-muted/30 p-3">
            <p className="text-sm">
              Sürüm {report.version} · durum {STATUS_LABEL[report.status] ?? report.status}
              {report.content_sha256 ? ` · hash ${report.content_sha256.slice(0, 12)}…` : ""}
            </p>
            {report.status === "ready" ? (
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="outline"
                  disabled={busy}
                  onClick={() => void download("pdf")}
                >
                  PDF indir
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={busy}
                  onClick={() => void download("xlsx")}
                >
                  Excel indir
                </Button>
              </div>
            ) : null}
            <p className="text-sm">
              Doğrulama:{" "}
              <a className="font-medium text-primary underline" href={`/dogrula/${report.id}`}>
                rapor kimliği ve hash
              </a>
            </p>
          </div>
        ) : null}
        {error ? (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
