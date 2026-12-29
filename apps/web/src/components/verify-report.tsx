"use client";

import { FormEvent, useEffect, useState } from "react";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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

  return (
    <Card>
      <CardHeader>
        <CardTitle>Rapor doğrulama</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-sm">
          Bu sayfa yalnız rapor kimliği, hash ve durum gösterir. Kişisel veri yoktur.
        </p>
        <dl className="space-y-1 text-sm">
          <div>
            <dt className="font-medium">Rapor ID</dt>
            <dd>{data.report_id}</dd>
          </div>
          <div>
            <dt className="font-medium">SHA-256</dt>
            <dd className="break-all">{data.content_sha256 ?? "yok"}</dd>
          </div>
          <div>
            <dt className="font-medium">Durum</dt>
            <dd>{STATUS_LABEL[data.status] ?? data.status}</dd>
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
        <form className="space-y-2" onSubmit={(event) => void onSubmit(event)}>
          <label className="block text-sm font-medium" htmlFor="pdf">
            PDF yükleyerek bütünlük kontrolü
          </label>
          <input id="pdf" name="pdf" type="file" accept="application/pdf" />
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
  );
}
