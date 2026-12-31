"use client";

import { FormEvent, useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { StatePanel } from "@/components/state-panel";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiPath } from "@/lib/api";

type Verify = {
  report_id: string;
  content_sha256: string | null;
  status: string;
  matches?: boolean;
};

const STATUS_LABEL: Record<string, string> = {
  gecerli: "Geçerli",
  iptal: "İptal",
  gecersiz: "Geçersiz",
  hazirlaniyor: "Hazırlanıyor",
};

function Field({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="space-y-1">
      <dt className="text-caption text-muted-foreground">{label}</dt>
      <dd className={mono ? "break-all font-mono text-sm" : "text-sm font-medium"}>{value}</dd>
    </div>
  );
}

export function VerifyReport({ reportId }: { reportId: string }) {
  const [data, setData] = useState<Verify | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(apiPath(`/public/reports/${reportId}`))
      .then(async (response) => {
        if (!response.ok) throw new Error("not_found");
        setData((await response.json()) as Verify);
      })
      .catch(() => setError("Rapor doğrulanamadı. Kimliği kontrol edip yeniden deneyin."));
  }, [reportId]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem("pdf") as HTMLInputElement | null;
    const file = input?.files?.[0];
    if (!file || busy) return;
    setBusy(true);
    setError(null);
    try {
      const response = await fetch(apiPath(`/public/reports/${reportId}/verify`), {
        method: "POST",
        headers: { "content-type": "application/pdf" },
        body: file,
      });
      if (!response.ok) throw new Error("verify_failed");
      setData((await response.json()) as Verify);
    } catch {
      setError("PDF doğrulanamadı. Dosyanın özgün kopya olduğundan emin olun.");
    } finally {
      setBusy(false);
    }
  }

  if (error && !data)
    return <StatePanel kind="error" title="Doğrulama yapılamadı" detail={error} />;
  if (!data) return <StatePanel kind="loading" title="Rapor durumu sorgulanıyor" />;

  const statusText = STATUS_LABEL[data.status] ?? data.status;

  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="space-y-1">
        <h1 className="page-title">Rapor doğrulama</h1>
        <p className="page-lead">
          Bu sayfa yalnız rapor kimliği, hash ve durum gösterir. Kişisel veri yoktur.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Kayıtlı rapor</CardTitle>
          <CardDescription>Kimlik ve özet, sistem kopyasıyla karşılaştırılır.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <dl className="grid gap-3 sm:grid-cols-2">
            <Field label="Rapor ID" value={data.report_id} mono />
            <div className="space-y-1">
              <dt className="text-caption text-muted-foreground">Durum</dt>
              <dd>
                <Badge tone={statusTone(data.status)}>{statusText}</Badge>
              </dd>
            </div>
            <div className="space-y-1 sm:col-span-2">
              <dt className="text-caption text-muted-foreground">SHA-256</dt>
              <dd className="break-all font-mono text-sm">{data.content_sha256 ?? "yok"}</dd>
            </div>
          </dl>
          {data.matches === false ? (
            <StatePanel
              kind="error"
              title="PDF eşleşmedi"
              detail="Yüklenen dosya kayıtlı hash ile uyuşmuyor. Kurcalanmış kopya doğrulamadan geçmez."
            />
          ) : null}
          {data.matches === true ? (
            <StatePanel kind="success" title="PDF kayıtlı kopya ile eşleşti" />
          ) : null}
          <form className="space-y-3" onSubmit={(event) => void onSubmit(event)}>
            <div className="space-y-2">
              <Label htmlFor="pdf">PDF yükleyerek bütünlük kontrolü</Label>
              <Input id="pdf" name="pdf" type="file" accept="application/pdf" />
            </div>
            <Button type="submit" disabled={busy}>
              {busy ? "Kontrol ediliyor…" : "PDF doğrula"}
            </Button>
          </form>
          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
