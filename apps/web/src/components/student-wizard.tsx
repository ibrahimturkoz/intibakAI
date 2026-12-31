"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { ReportPanel } from "@/components/report-panel";
import { StatePanel } from "@/components/state-panel";
import { Badge, dispositionTone, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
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

const TRACK_STEPS = ["Gönderildi", "Ön inceleme", "Komisyon", "Karar"] as const;

function trackIndex(status: string): number {
  if (status === "decided") return 3;
  if (status === "awaiting_commission" || status === "in_review") return 2;
  if (status === "processing") return 1;
  if (status === "submitted" || status === "queued") return 0;
  return -1;
}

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
  const steps = ["Tür", "Belge", "Eşleme", "Gönder"] as const;
  const stage = trackIndex(detail.status);

  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <h1 className="page-title">{draft ? "Başvuru sihirbazı" : "Durum takibi"}</h1>
          <p className="page-lead">{detail.next_step}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="info">{typeLabel(detail.application_type)}</Badge>
          <Badge tone={statusTone(detail.status)}>{statusLabel(detail.status)}</Badge>
        </div>
      </div>
      {saved ? (
        <p className="text-sm text-muted-foreground" role="status">
          {saved}
        </p>
      ) : null}
      {jobNote ? (
        <p
          className="rounded-lg border border-info/20 bg-info-muted px-3 py-2 text-sm text-info"
          role="status"
        >
          {jobNote}
        </p>
      ) : null}
      {detail.missing_docs ? (
        <p
          role="status"
          className="rounded-lg border border-warning/20 bg-warning-muted p-3 text-sm text-warning"
        >
          Yabancı dilde onaylı Türkçe içerik yok: eksik evrak / elle kontrol. Başvuru durmaz; ön
          inceleme komisyona gider.
        </p>
      ) : null}

      {draft ? (
        <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4" aria-label="Sihirbaz adımları">
          {steps.map((label, index) => {
            const current = step === index + 1;
            return (
              <li key={label}>
                <Button
                  type="button"
                  variant={current ? "default" : "outline"}
                  className="h-auto w-full justify-start gap-2 whitespace-normal py-2.5"
                  aria-current={current ? "step" : undefined}
                  onClick={() => setStep(index + 1)}
                >
                  <span
                    className={
                      current
                        ? "inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-primary-foreground/15 text-xs font-semibold"
                        : "inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-semibold text-muted-foreground"
                    }
                    aria-hidden="true"
                  >
                    {index + 1}
                  </span>
                  {index + 1}. {label}
                </Button>
              </li>
            );
          })}
        </ol>
      ) : null}

      {draft && step === 1 ? (
        <Card>
          <CardHeader>
            <CardTitle>Başvuru türü</CardTitle>
            <CardDescription>
              Muafiyet, DGS veya yatay geçiş seçin. Taslak otomatik kaydedilir.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {TYPES.map((item) => {
              const selected = detail.application_type === item.value;
              return (
                <label
                  key={item.value}
                  className={
                    selected
                      ? "flex cursor-pointer items-center gap-3 rounded-md border border-primary bg-secondary px-3 py-3 text-sm"
                      : "flex cursor-pointer items-center gap-3 rounded-md border border-border bg-card px-3 py-3 text-sm hover:bg-muted/60"
                  }
                >
                  <input
                    type="radio"
                    name="application_type"
                    checked={selected}
                    onChange={() => void setType(item.value)}
                  />
                  {item.label}
                </label>
              );
            })}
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
            <CardDescription>
              Transkript yükleyin veya demo için bir sentetik senaryo seçin.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {uploadsEnabled ? (
              <form className="space-y-3" onSubmit={(event) => void uploadFile(event)}>
                <div className="space-y-2">
                  <Label htmlFor="file">Transkript (PDF/PNG/JPG)</Label>
                  <Input id="file" name="file" type="file" accept=".pdf,.png,.jpg,.jpeg" />
                </div>
                <Button type="submit" disabled={busy}>
                  Yükle
                </Button>
              </form>
            ) : (
              <p
                role="status"
                className="rounded-lg border border-info/20 bg-info-muted px-3 py-2 text-sm text-info"
              >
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
              <ul className="space-y-2">
                {detail.documents.map((doc) => {
                  const poor = doc.readability_level === "poor" || doc.needs_review;
                  return (
                    <li
                      key={doc.id}
                      className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm"
                    >
                      <p>
                        Durum: {doc.status} · ilerleme %{doc.progress}
                        {doc.readability_score != null
                          ? ` · Okunabilirlik skoru ${Math.round(doc.readability_score * 100)}`
                          : null}
                      </p>
                      {poor ? (
                        <p className="mt-1 rounded-md bg-warning-muted px-2 py-1 text-warning">
                          Sayfa okunabilirliği düşük, yeniden yükleyin.
                        </p>
                      ) : null}
                    </li>
                  );
                })}
              </ul>
            )}
            <div className="space-y-2">
              <p className="field-label">Sentetik senaryo</p>
              <div className="grid gap-2">
                {filteredCases.map((item) => {
                  const selected = !uploadsEnabled && detail.draft_payload.case_id === item.case_id;
                  return (
                    <Button
                      key={item.case_id}
                      type="button"
                      variant={selected ? "default" : "outline"}
                      className="h-auto w-full justify-start whitespace-normal py-2.5 text-left"
                      aria-pressed={
                        uploadsEnabled ? undefined : detail.draft_payload.case_id === item.case_id
                      }
                      onClick={() => void attachCase(item.case_id)}
                    >
                      {item.label}
                    </Button>
                  );
                })}
              </div>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {draft && step === 3 ? (
        <Card>
          <CardHeader>
            <CardTitle>Ders eşlemesi</CardTitle>
            <CardDescription>
              Kaynak derslerin hedef derslerle eşleşmesini kontrol edin.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {(detail.draft_payload.requested_maps ?? []).length === 0 ? (
              <StatePanel kind="empty" title="Eşleme yok" detail="Önce sentetik senaryo seçin." />
            ) : (
              <ul className="divide-y divide-border overflow-hidden rounded-lg border border-border">
                {(detail.draft_payload.requested_maps ?? []).map((row) => (
                  <li
                    key={`${row.source_codes.join("+")}-${row.target_code}`}
                    className="bg-card px-3 py-2.5 font-mono text-sm"
                  >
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
        <>
          {stage >= 0 ? (
            <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4" aria-label="Başvuru aşamaları">
              {TRACK_STEPS.map((label, index) => {
                const current = stage === index;
                const done = stage > index;
                return (
                  <li
                    key={label}
                    aria-current={current ? "step" : undefined}
                    className={
                      current
                        ? "rounded-md border border-primary bg-secondary px-3 py-2.5 text-sm font-medium text-secondary-foreground"
                        : done
                          ? "rounded-md border border-success/20 bg-success-muted px-3 py-2.5 text-sm text-success"
                          : "rounded-md border border-border bg-card px-3 py-2.5 text-sm text-muted-foreground"
                    }
                  >
                    <span className="mr-2 inline-flex size-6 items-center justify-center rounded-full bg-muted text-xs font-semibold text-foreground">
                      {index + 1}
                    </span>
                    {label}
                  </li>
                );
              })}
            </ol>
          ) : null}
          <Card>
            <CardHeader>
              <CardTitle>Ön inceleme önerisi</CardTitle>
              <CardDescription>
                Yapay zeka önerisi karar değildir. Nihai işlem komisyondadır.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {detail.recommendation ? (
                <>
                  <p className="text-sm">{detail.recommendation.summary}</p>
                  <ul className="space-y-2">
                    {detail.recommendation.items.map((item) => {
                      const leave = item.disposition === "komisyona_birak";
                      return (
                        <li
                          key={`${item.target_code}-${item.source_codes.join("+")}`}
                          className="space-y-2 rounded-lg border border-border bg-muted/30 px-3 py-2.5"
                        >
                          <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                            <p className="font-mono text-sm">
                              {item.source_codes.join(" + ")} → {item.target_code}
                            </p>
                            <Badge tone={dispositionTone(item.disposition)}>
                              {dispositionLabel(item.disposition)}
                            </Badge>
                          </div>
                          {leave ? (
                            <p
                              role="status"
                              className="rounded-md border border-warning/20 bg-warning-muted px-2 py-1.5 text-sm font-medium text-warning"
                            >
                              Komisyona bırak. Sistem önerisi görünür; karar kilitlenmez.
                            </p>
                          ) : null}
                          {item.rationale ? (
                            <p className="text-sm text-muted-foreground">{item.rationale}</p>
                          ) : null}
                        </li>
                      );
                    })}
                  </ul>
                </>
              ) : (
                <StatePanel
                  kind={
                    detail.status === "queued" || detail.status === "processing"
                      ? "loading"
                      : "empty"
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
        </>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
