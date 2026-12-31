"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { ReportPanel } from "@/components/report-panel";
import { StatePanel } from "@/components/state-panel";
import { Badge, statusTone, type BadgeTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, errorMessage } from "@/lib/api";
import { dispositionLabel, statusLabel, typeLabel } from "@/lib/copy";

type Grade = {
  raw: string | null;
  table: string;
  converted_letter: string | null;
  converted_hundred: number | null;
};

type Item = {
  source_codes: string[];
  target_code: string;
  disposition: string;
  rationale: string;
  flags: string[];
  sources: { document_id: string; page: number; excerpt: string }[];
  signals: {
    combined: number | null;
    weekly_topics: number | null;
    learning_outcomes: number | null;
  };
  grade: Grade;
};

type Course = {
  code: string;
  name: string;
  ects?: number;
  grade_raw?: string;
  content?: { weekly_topics?: string[]; language?: string };
};

type Detail = {
  id: string;
  application_type: string;
  status: string;
  missing_docs: boolean;
  draft_payload: { source_courses?: Course[]; target_courses?: Course[] };
  recommendation: { summary: string; items: Item[]; flags: string[] } | null;
  decisions: {
    id: string;
    outcome: string;
    rationale: string | null;
    target_course_code: string;
    exception_kind: string | null;
    undone_at: string | null;
    ai_suggested: boolean;
  }[];
};

const TABLE_LABEL: Record<string, string> = {
  yok_four_to_hundred: "YÖK 4'lük dönüşüm",
  source_hundred: "Üniversite 100'lük tablo",
  source_letter_range: "Üniversite harf aralığı",
  pass_only: "Başarılı/geçer",
  none: "Dönüşüm yok",
};

const DISPOSITION_TONE: Record<string, BadgeTone> = {
  muaf_onerisi: "success",
  ret_onerisi: "danger",
  komisyona_birak: "warning",
};

function dispositionTone(value: string): BadgeTone {
  return DISPOSITION_TONE[value] ?? "neutral";
}

function Field({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <p className="text-caption text-muted-foreground">{label}</p>
      <p className="text-sm font-medium">{value}</p>
    </div>
  );
}

function ScoreTile({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-md border border-border bg-muted/40 px-3 py-2">
      <p className="text-caption text-muted-foreground">{label}</p>
      <p className="font-heading text-heading font-semibold tabular-nums">{value}</p>
    </div>
  );
}

export function CommissionReview({
  applicationId,
  canFinalize,
}: {
  applicationId: string;
  canFinalize: boolean;
}) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [rationale, setRationale] = useState("");
  const [exceptionRationale, setExceptionRationale] = useState("");
  const [mergeSources, setMergeSources] = useState("");
  const [extraTarget, setExtraTarget] = useState("");

  const load = useCallback(async () => {
    setDetail(await api<Detail>(`/commission/applications/${applicationId}`));
  }, [applicationId]);

  useEffect(() => {
    load().catch((err: unknown) => setError(errorMessage(err).text));
  }, [load]);

  async function decide(item: Item, outcome: "onay" | "red" | "degisiklik") {
    if (busy) return;
    if (rationale.trim().length < 8) {
      setError("Onay, red veya değişiklik için gerekçe zorunludur.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api(`/commission/applications/${applicationId}/decisions`, {
        method: "POST",
        body: JSON.stringify({
          target_code: item.target_code,
          source_codes: item.source_codes,
          outcome,
          rationale,
        }),
      });
      await load();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function saveException(kind: "ects_cap" | "merge" | "multi_target", item?: Item) {
    if (busy) return;
    if (exceptionRationale.trim().length < 8) {
      setError("İstisna gerekçesiz kaydedilemez.");
      return;
    }
    const mergeCount = mergeSources
      .split(",")
      .map((code) => code.trim())
      .filter(Boolean).length;
    if (kind === "merge" && mergeCount < 3) {
      setError("Birleştirme için en az üç kaynak kodu girin.");
      return;
    }
    if (kind === "multi_target" && extraTarget.trim().length < 1) {
      setError("Bir kaynağın birden fazla hedefe sayılması için ek hedef kodu girin.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api(`/commission/applications/${applicationId}/exceptions`, {
        method: "POST",
        body: JSON.stringify({
          kind,
          rationale: exceptionRationale,
          source_codes:
            kind === "merge"
              ? mergeSources
                  .split(",")
                  .map((code) => code.trim())
                  .filter(Boolean)
              : (item?.source_codes ?? []),
          target_codes:
            kind === "multi_target"
              ? [item?.target_code ?? "", extraTarget.trim()].filter(Boolean)
              : [item?.target_code ?? ""],
        }),
      });
      await load();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function undo() {
    if (busy) return;
    setBusy(true);
    try {
      await api(`/commission/applications/${applicationId}/undo`, { method: "POST" });
      await load();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function finalize(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      await api(`/commission/applications/${applicationId}/finalize`, { method: "POST" });
      await load();
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  if (error && !detail)
    return <StatePanel kind="error" title="İnceleme yüklenemedi" detail={error} />;
  if (!detail) return <StatePanel kind="loading" title="Karşılaştırma yükleniyor" />;
  if (!detail.recommendation) {
    return (
      <StatePanel kind="empty" title="Öneri yok" detail="Öğrenci başvurusu henüz gönderilmedi." />
    );
  }

  const sources = Object.fromEntries(
    (detail.draft_payload.source_courses ?? []).map((c) => [c.code, c]),
  );
  const targets = Object.fromEntries(
    (detail.draft_payload.target_courses ?? []).map((c) => [c.code, c]),
  );
  const locked = detail.status === "decided";

  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <h1 className="page-title">Yan yana karşılaştırma</h1>
          <p className="page-lead">{detail.recommendation.summary}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="info">{typeLabel(detail.application_type)}</Badge>
          <Badge tone={statusTone(detail.status)}>{statusLabel(detail.status)}</Badge>
        </div>
      </div>
      {detail.missing_docs ? (
        <p
          role="status"
          className="rounded-lg border border-warning/20 bg-warning-muted p-3 text-sm text-warning"
        >
          Eksik evrak / elle kontrol. Ön inceleme sonucu komisyondadır; başvuru durmamıştır.
        </p>
      ) : null}

      {detail.recommendation.items.map((item) => {
        const leave = item.disposition === "komisyona_birak";
        return (
          <Card key={`${item.target_code}-${item.source_codes.join("+")}`}>
            <CardHeader>
              <CardTitle>
                {item.source_codes.join(" + ")} → {item.target_code}
              </CardTitle>
              <CardDescription>
                Kaynak ve hedef dersi, skoru ve not dönüşümünü birlikte inceleyin.
              </CardDescription>
              <CardAction>
                <Badge tone={dispositionTone(item.disposition)}>
                  {dispositionLabel(item.disposition)}
                </Badge>
              </CardAction>
            </CardHeader>
            <CardContent className="space-y-4">
              {leave ? (
                <p
                  role="status"
                  className="rounded-lg border border-warning/20 bg-warning-muted px-3 py-2 text-sm font-medium text-warning"
                >
                  Komisyona bırak. Sistem önerisi görünür; karar kilitlenmez.
                </p>
              ) : (
                <p className="text-sm text-muted-foreground">
                  {dispositionLabel(item.disposition)}
                </p>
              )}
              <div className="grid gap-3 md:grid-cols-2">
                <section className="space-y-3 rounded-lg border border-border bg-muted/30 p-3">
                  <h2 className="text-sm font-medium">Kaynak ders</h2>
                  {item.source_codes.map((code) => (
                    <div key={code} className="grid gap-2 sm:grid-cols-2">
                      <Field label="Kod" value={code} />
                      <Field label="Ad" value={sources[code]?.name ?? "—"} />
                      <Field label="AKTS" value={sources[code]?.ects ?? "—"} />
                      <Field label="Ham not" value={sources[code]?.grade_raw ?? "—"} />
                    </div>
                  ))}
                </section>
                <section className="space-y-3 rounded-lg border border-border bg-muted/30 p-3">
                  <h2 className="text-sm font-medium">Hedef ders</h2>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <Field label="Kod" value={item.target_code} />
                    <Field label="Ad" value={targets[item.target_code]?.name ?? "—"} />
                    <Field label="AKTS" value={targets[item.target_code]?.ects ?? "—"} />
                  </div>
                </section>
              </div>
              <div className="rounded-lg border border-border bg-card px-3 py-2">
                <p className="text-caption text-muted-foreground">Gerekçe</p>
                <p className="text-sm">{item.rationale}</p>
              </div>
              <div className="space-y-2">
                <h2 className="text-sm font-medium">Skor</h2>
                <div className="grid gap-2 sm:grid-cols-3">
                  <ScoreTile label="Birleşik" value={item.signals.combined ?? "—"} />
                  <ScoreTile label="Konu" value={item.signals.weekly_topics ?? "—"} />
                  <ScoreTile label="Kazanım" value={item.signals.learning_outcomes ?? "—"} />
                </div>
              </div>
              <div className="space-y-2">
                <h2 className="text-sm font-medium">Not dönüşümü</h2>
                <div className="grid gap-3 rounded-lg border border-border bg-muted/30 p-3 sm:grid-cols-2 lg:grid-cols-4">
                  <Field label="Ham not" value={item.grade.raw ?? "—"} />
                  <Field label="Tablo" value={TABLE_LABEL[item.grade.table] ?? item.grade.table} />
                  <Field label="Dönüşmüş harf" value={item.grade.converted_letter ?? "—"} />
                  <Field label="Dönüşmüş 100'lük" value={item.grade.converted_hundred ?? "—"} />
                </div>
              </div>
              <div className="space-y-2">
                <h2 className="text-sm font-medium">Kaynak belge</h2>
                {item.sources.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Kaynak belge kaydı yok.</p>
                ) : (
                  <ul className="space-y-2">
                    {item.sources.map((source) => (
                      <li
                        key={`${source.document_id}-${source.page}`}
                        className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm"
                      >
                        <p className="font-medium">
                          Kaynak belge {source.document_id}, sayfa {source.page}
                        </p>
                        {source.excerpt ? (
                          <p className="mt-1 text-muted-foreground">{source.excerpt}</p>
                        ) : null}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div className="space-y-3 rounded-lg border border-border bg-muted/20 p-3">
                <div className="space-y-2">
                  <Label htmlFor={`rationale-${item.target_code}`}>Komisyon gerekçesi</Label>
                  <Textarea
                    id={`rationale-${item.target_code}`}
                    value={rationale}
                    onChange={(event) => setRationale(event.target.value)}
                  />
                </div>
                <div
                  role="group"
                  aria-label="Komisyon kararı"
                  className="flex flex-col gap-2 sm:flex-row sm:flex-wrap"
                >
                  <Button
                    type="button"
                    className="sm:min-w-28"
                    disabled={busy || locked}
                    onClick={() => void decide(item, "onay")}
                  >
                    Onay
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    className="sm:min-w-28"
                    disabled={busy || locked}
                    onClick={() => void decide(item, "red")}
                  >
                    Red
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    className="sm:min-w-28"
                    disabled={busy || locked}
                    onClick={() => void decide(item, "degisiklik")}
                  >
                    Değişiklik
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}

      <Card>
        <CardHeader>
          <CardTitle>Komisyon istisnaları</CardTitle>
          <CardDescription>
            İstisna, birleştirme ve çoklu hedef işlemleri gerekçesiz kaydedilemez.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-2">
            <Label htmlFor="exception-rationale">İstisna gerekçesi (zorunlu)</Label>
            <Textarea
              id="exception-rationale"
              value={exceptionRationale}
              onChange={(event) => setExceptionRationale(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="merge-sources">
              Birleştirilecek kaynak kodları (en az 3, virgülle)
            </Label>
            <Input
              id="merge-sources"
              value={mergeSources}
              onChange={(event) => setMergeSources(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="extra-target">Ek hedef ders kodu</Label>
            <Input
              id="extra-target"
              value={extraTarget}
              onChange={(event) => setExtraTarget(event.target.value)}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              disabled={busy || locked}
              onClick={() => void saveException("ects_cap", detail.recommendation?.items[0])}
            >
              %50 AKTS istisnası
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={busy || locked}
              onClick={() => void saveException("merge", detail.recommendation?.items[0])}
            >
              2’den fazla kaynak birleştir
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={busy || locked}
              onClick={() => void saveException("multi_target", detail.recommendation?.items[0])}
            >
              Bir kaynağı birden fazla hedefe say
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Kayıtlı komisyon işlemleri</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {detail.decisions.filter((row) => !row.undone_at).length === 0 ? (
            <StatePanel kind="empty" title="Henüz komisyon işlemi yok" />
          ) : (
            <ul className="divide-y divide-border overflow-hidden rounded-lg border border-border">
              {detail.decisions
                .filter((row) => !row.undone_at)
                .map((row) => (
                  <li key={row.id} className="space-y-1 bg-card px-3 py-2.5 text-sm">
                    <p className="font-medium">
                      {row.target_course_code}: {row.outcome}
                      {row.exception_kind ? ` (${row.exception_kind})` : ""}
                    </p>
                    <p className="text-muted-foreground">
                      {row.rationale}
                      {row.ai_suggested ? " · AI kaydı reddedilir" : ""}
                    </p>
                  </li>
                ))}
            </ul>
          )}
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              disabled={busy || locked}
              onClick={() => void undo()}
            >
              Son işlemi geri al
            </Button>
            {canFinalize ? (
              <form onSubmit={(event) => void finalize(event)}>
                <Button type="submit" disabled={busy || locked}>
                  İncelemeyi kapat
                </Button>
              </form>
            ) : (
              <p className="text-sm text-muted-foreground">
                İncelemeyi kapatmak komisyon başkanındadır.
              </p>
            )}
          </div>
          {detail.status === "decided" ? (
            <StatePanel
              kind="success"
              title="Komisyon işlemi kaydedildi"
              detail="AI çıktısı karar olarak yazılmadı."
            />
          ) : null}
        </CardContent>
      </Card>
      <ReportPanel
        applicationId={applicationId}
        canGenerate
        decided={detail.status === "decided"}
      />
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
