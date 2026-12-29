"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { ReportPanel } from "@/components/report-panel";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, apiPath, errorMessage } from "@/lib/api";
import { dispositionLabel, statusLabel, typeLabel } from "@/lib/copy";

type DocumentRow = {
  id: string;
  status: string;
  progress: number;
  readability_level: string | null;
  readability_score: number | null;
  needs_review: boolean;
};

type RecommendationItem = {
  source_codes: string[];
  target_code: string;
  disposition: string;
  rationale: string;
  flags: string[];
};

type SubmitAccepted = {
  job_id: string;
  application_id: string;
  status: string;
};

type Detail = {
  id: string;
  application_type: string;
  status: string;
  missing_docs: boolean;
  next_step: string;
  draft_payload: {
    case_id?: string;
    source_courses?: { code: string; name: string; grade_raw?: string }[];
    target_courses?: { code: string; name: string }[];
    requested_maps?: { source_codes: string[]; target_code: string }[];
  };
  recommendation: {
    kind: string;
    commission_status: string;
    summary: string;
    items: RecommendationItem[];
    flags: string[];
  } | null;
  documents: DocumentRow[];
};

type SyntheticCase = { case_id: string; application_type: string; label: string };

const TYPES = [
  { value: "muafiyet", label: "Ders muafiyeti" },
  { value: "dgs", label: "DGS" },
  { value: "yatay_gecis", label: "Yatay geçiş" },
] as const;

export function StudentWizard({ applicationId }: { applicationId: string }) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [cases, setCases] = useState<SyntheticCase[]>([]);
  const [uploadsEnabled, setUploadsEnabled] = useState(true);
  const [step, setStep] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [idempotency] = useState(() => crypto.randomUUID());
  const [jobNote, setJobNote] = useState<string | null>(null);

  const load = useCallback(async () => {
    const data = await api<Detail>(`/applications/${applicationId}`);
    setDetail(data);
  }, [applicationId]);

  useEffect(() => {
    load().catch((err: unknown) => setError(errorMessage(err).text));
    api<{ cases: SyntheticCase[]; uploads_enabled?: boolean }>("/synthetic/cases")
      .then((payload) => {
        setCases(payload.cases);
        setUploadsEnabled(payload.uploads_enabled !== false);
      })
      .catch(() => undefined);
  }, [load]);

  useEffect(() => {
    if (!detail || detail.status !== "draft") return;
    const handle = window.setTimeout(() => {
      api(`/applications/${applicationId}`, {
        method: "PATCH",
        body: JSON.stringify({
          application_type: detail.application_type,
          draft_payload: detail.draft_payload,
        }),
      })
        .then(() => setSaved("Taslak kaydedildi"))
        .catch(() => setSaved("Taslak kaydedilemedi"));
    }, 800);
    return () => window.clearTimeout(handle);
  }, [applicationId, detail]);

  const filteredCases = useMemo(
    () => cases.filter((item) => item.application_type === detail?.application_type),
    [cases, detail?.application_type],
  );

  async function setType(application_type: string) {
    if (!detail || detail.status !== "draft") return;
    const next = await api<Detail>(`/applications/${applicationId}`, {
      method: "PATCH",
      body: JSON.stringify({ application_type }),
    });
    setDetail(next);
  }

  async function attachCase(case_id: string) {
    const next = await api<Detail>(`/applications/${applicationId}/synthetic-case`, {
      method: "POST",
      body: JSON.stringify({ case_id }),
    });
    setDetail(next);
  }

  async function uploadFile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file || busy) return;
    setBusy(true);
    setError(null);
    try {
      const issued = await api<{
        document_id: string;
        upload_url: string;
        fields: Record<string, string>;
      }>(`/applications/${applicationId}/documents/upload-url`, {
        method: "POST",
        body: JSON.stringify({
          content_type:
            file.type === "image/png" || file.type === "image/jpeg" ? file.type : "application/pdf",
          size_bytes: file.size,
          doc_type: "transcript",
        }),
      });
      if (issued.upload_url.startsWith("/documents/")) {
        await fetch(apiPath(issued.upload_url), {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": file.type || "application/pdf" },
          body: file,
        });
      } else {
        const body = new FormData();
        Object.entries(issued.fields).forEach(([key, value]) => body.append(key, value));
        body.append("file", file);
        await fetch(issued.upload_url, { method: "POST", body });
      }
      await api(`/documents/${issued.document_id}/complete`, { method: "POST" });
      await load();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const accepted = await api<SubmitAccepted>(`/applications/${applicationId}/submit`, {
        method: "POST",
        body: JSON.stringify({ idempotency_key: idempotency }),
      });
      setJobNote(`Sıraya alındı (${accepted.job_id}). İlerleme izleniyor.`);
      await watchProgress();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function watchProgress() {
    await new Promise<void>((resolve, reject) => {
      const source = new EventSource(apiPath(`/applications/${applicationId}/events`));
      const finish = () => {
        source.close();
        resolve();
      };
      source.addEventListener("progress", (event) => {
        const payload = JSON.parse((event as MessageEvent<string>).data) as Detail;
        setDetail(payload);
      });
      source.addEventListener("done", (event) => {
        const payload = JSON.parse((event as MessageEvent<string>).data) as Detail;
        setDetail(payload);
        setJobNote(null);
        finish();
      });
      source.addEventListener("timeout", () => {
        void load().then(finish).catch(reject);
      });
      source.addEventListener("error", () => {
        void load()
          .then(finish)
          .catch(() => reject(new Error("progress")));
      });
    });
  }

  async function undo() {
    if (busy) return;
    setBusy(true);
    try {
      const next = await api<Detail>(`/applications/${applicationId}/undo`, { method: "POST" });
      setDetail(next);
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  if (error && !detail)
    return <StatePanel kind="error" title="Başvuru yüklenemedi" detail={error} />;
  if (!detail) return <StatePanel kind="loading" title="Başvuru yükleniyor" />;

  const draft = detail.status === "draft";

  return (
    <div className="space-y-4">
      <AiDisclaimer />
      <h1 className="text-xl font-semibold">Başvuru sihirbazı</h1>
      <p className="text-sm text-muted-foreground">
        {typeLabel(detail.application_type)} · {statusLabel(detail.status)}
      </p>
      <p className="text-sm">{detail.next_step}</p>
      {saved ? (
        <p className="text-sm" role="status">
          {saved}
        </p>
      ) : null}
      {jobNote ? (
        <p className="text-sm" role="status">
          {jobNote}
        </p>
      ) : null}
      {detail.missing_docs ? (
        <p role="status" className="rounded-lg border border-border bg-muted p-3 text-sm">
          Yabancı dilde onaylı Türkçe içerik yok: eksik evrak / elle kontrol. Başvuru durmaz; ön
          inceleme komisyona gider.
        </p>
      ) : null}

      {draft ? (
        <ol className="flex flex-wrap gap-2 text-sm" aria-label="Sihirbaz adımları">
          {["Tür", "Belge", "Eşleme", "Gönder"].map((label, index) => (
            <li key={label}>
              <Button
                type="button"
                size="sm"
                variant={step === index + 1 ? "default" : "outline"}
                onClick={() => setStep(index + 1)}
              >
                {index + 1}. {label}
              </Button>
            </li>
          ))}
        </ol>
      ) : null}

      {draft && step === 1 ? (
        <Card>
          <CardHeader>
            <CardTitle>Başvuru türü</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {TYPES.map((item) => (
              <label key={item.value} className="flex items-center gap-2 text-sm">
                <input
                  type="radio"
                  name="application_type"
                  checked={detail.application_type === item.value}
                  onChange={() => void setType(item.value)}
                />
                {item.label}
              </label>
            ))}
            <p className="text-sm text-muted-foreground">
              Lisansüstü başvuru türü bu fazda kapalıdır.
            </p>
          </CardContent>
        </Card>
      ) : null}

      {draft && step === 2 ? (
        <Card>
          <CardHeader>
            <CardTitle>Belge ve sentetik senaryo</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {uploadsEnabled ? (
              <form className="space-y-2" onSubmit={(event) => void uploadFile(event)}>
                <label className="text-sm font-medium" htmlFor="file">
                  Transkript (PDF/PNG/JPG)
                </label>
                <input id="file" name="file" type="file" accept=".pdf,.png,.jpg,.jpeg" />
                <Button type="submit" disabled={busy}>
                  Yükle
                </Button>
              </form>
            ) : (
              <p className="text-sm text-muted-foreground">
                Demo modunda belge yükleme kapalıdır. Aşağıdan bir sentetik senaryo seçin.
              </p>
            )}
            {!uploadsEnabled ? null : detail.documents.length === 0 ? (
              <StatePanel
                kind="empty"
                title="Henüz belge yok"
                detail="Sentetik senaryo ile de devam edebilirsiniz."
              />
            ) : (
              <ul className="space-y-2 text-sm">
                {detail.documents.map((doc) => (
                  <li key={doc.id}>
                    Durum: {doc.status} · ilerleme %{doc.progress}
                    {doc.readability_score != null
                      ? ` · Okunabilirlik skoru ${Math.round(doc.readability_score * 100)}`
                      : null}
                    {doc.readability_level === "poor" || doc.needs_review
                      ? " — Sayfa okunabilirliği düşük, yeniden yükleyin."
                      : null}
                  </li>
                ))}
              </ul>
            )}
            <div className="space-y-2">
              <p className="text-sm font-medium">Sentetik senaryo</p>
              {filteredCases.map((item) => (
                <Button
                  key={item.case_id}
                  type="button"
                  variant={
                    !uploadsEnabled && detail.draft_payload.case_id === item.case_id
                      ? "default"
                      : "outline"
                  }
                  aria-pressed={
                    uploadsEnabled ? undefined : detail.draft_payload.case_id === item.case_id
                  }
                  onClick={() => void attachCase(item.case_id)}
                >
                  {item.label}
                </Button>
              ))}
            </div>
          </CardContent>
        </Card>
      ) : null}

      {draft && step === 3 ? (
        <Card>
          <CardHeader>
            <CardTitle>Ders eşlemesi</CardTitle>
          </CardHeader>
          <CardContent>
            {(detail.draft_payload.requested_maps ?? []).length === 0 ? (
              <StatePanel kind="empty" title="Eşleme yok" detail="Önce sentetik senaryo seçin." />
            ) : (
              <ul className="space-y-2 text-sm">
                {(detail.draft_payload.requested_maps ?? []).map((row) => (
                  <li key={`${row.source_codes.join("+")}-${row.target_code}`}>
                    {row.source_codes.join(" + ")} → {row.target_code}
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      ) : null}

      {draft && step === 4 ? (
        <Card>
          <CardHeader>
            <CardTitle>Gönder</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-sm">Gönderince ön inceleme önerisi üretilir. Karar kilitlenmez.</p>
            <Button type="button" disabled={busy} onClick={() => void submit()}>
              {busy ? "Gönderiliyor…" : "Başvuruyu gönder"}
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {!draft ? (
        <Card>
          <CardHeader>
            <CardTitle>Durum takibi</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {detail.recommendation ? (
              <>
                <p className="text-sm">{detail.recommendation.summary}</p>
                <ul className="space-y-2 text-sm">
                  {detail.recommendation.items.map((item) => (
                    <li key={`${item.target_code}-${item.source_codes.join("+")}`}>
                      {item.source_codes.join(" + ")} → {item.target_code}:{" "}
                      {dispositionLabel(item.disposition)}
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <StatePanel
                kind={
                  detail.status === "queued" || detail.status === "processing" ? "loading" : "empty"
                }
                title={
                  detail.status === "queued" || detail.status === "processing"
                    ? "Öneri hazırlanıyor"
                    : "Öneri henüz yok"
                }
                detail="Başvuru kaydı duruyor. Yapay zeka önerisi karar değildir."
              />
            )}
            {detail.status !== "decided" ? (
              <Button type="button" variant="outline" disabled={busy} onClick={() => void undo()}>
                Gönderimi geri al
              </Button>
            ) : (
              <>
                <StatePanel kind="success" title="Komisyon incelemesi kaydedildi" />
                <ReportPanel applicationId={applicationId} canGenerate={false} decided />
              </>
            )}
          </CardContent>
        </Card>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
