"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { ReportPanel } from "@/components/report-panel";
import { StatePanel } from "@/components/state-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
    <div className="space-y-4">
      <AiDisclaimer />
      <h1 className="text-xl font-semibold">Yan yana karşılaştırma</h1>
      <p className="text-sm">
        {typeLabel(detail.application_type)} · {statusLabel(detail.status)}
      </p>
      {detail.missing_docs ? (
        <p className="rounded-lg border p-3 text-sm">
          Eksik evrak / elle kontrol. Ön inceleme sonucu komisyondadır; başvuru durmamıştır.
        </p>
      ) : null}
      <p className="text-sm">{detail.recommendation.summary}</p>

      {detail.recommendation.items.map((item) => {
        const leave = item.disposition === "komisyona_birak";
        return (
          <Card key={`${item.target_code}-${item.source_codes.join("+")}`}>
            <CardHeader>
              <CardTitle>
                {item.source_codes.join(" + ")} → {item.target_code}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {leave ? (
                <p role="status" className="text-sm font-medium">
                  Komisyona bırak. Sistem önerisi görünür; karar kilitlenmez.
                </p>
              ) : (
                <p className="text-sm">{dispositionLabel(item.disposition)}</p>
              )}
              <div className="grid gap-3 md:grid-cols-2">
                <section>
                  <h2 className="text-sm font-medium">Kaynak ders</h2>
                  {item.source_codes.map((code) => (
                    <p key={code} className="text-sm">
                      {code} {sources[code]?.name} · AKTS {sources[code]?.ects ?? "—"} · ham not{" "}
                      {sources[code]?.grade_raw ?? "—"}
                    </p>
                  ))}
                </section>
                <section>
                  <h2 className="text-sm font-medium">Hedef ders</h2>
                  <p className="text-sm">
                    {item.target_code} {targets[item.target_code]?.name} · AKTS{" "}
                    {targets[item.target_code]?.ects ?? "—"}
                  </p>
                </section>
              </div>
              <p className="text-sm">Gerekçe: {item.rationale}</p>
              <p className="text-sm">
                Skor: birleşik {item.signals.combined ?? "—"} · konu{" "}
                {item.signals.weekly_topics ?? "—"} · kazanım{" "}
                {item.signals.learning_outcomes ?? "—"}
              </p>
              <p className="text-sm">
                Ham not {item.grade.raw ?? "—"} ·{" "}
                {TABLE_LABEL[item.grade.table] ?? item.grade.table} · dönüşmüş{" "}
                {item.grade.converted_letter ?? "—"} / {item.grade.converted_hundred ?? "—"}
              </p>
              <ul className="text-sm">
                {item.sources.map((source) => (
                  <li key={`${source.document_id}-${source.page}`}>
                    Kaynak belge {source.document_id}, sayfa {source.page}
                    {source.excerpt ? ` — ${source.excerpt}` : ""}
                  </li>
                ))}
              </ul>
              <label
                className="block text-sm font-medium"
                htmlFor={`rationale-${item.target_code}`}
              >
                Komisyon gerekçesi
              </label>
              <textarea
                id={`rationale-${item.target_code}`}
                className="min-h-20 w-full rounded-lg border border-input bg-background p-2 text-sm"
                value={rationale}
                onChange={(event) => setRationale(event.target.value)}
              />
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  disabled={busy || locked}
                  onClick={() => void decide(item, "onay")}
                >
                  Onay
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={busy || locked}
                  onClick={() => void decide(item, "red")}
                >
                  Red
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  disabled={busy || locked}
                  onClick={() => void decide(item, "degisiklik")}
                >
                  Değişiklik
                </Button>
              </div>
            </CardContent>
          </Card>
        );
      })}

      <Card>
        <CardHeader>
          <CardTitle>Komisyon istisnaları</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <label className="text-sm font-medium" htmlFor="exception-rationale">
            İstisna gerekçesi (zorunlu)
          </label>
          <textarea
            id="exception-rationale"
            className="min-h-20 w-full rounded-lg border border-input bg-background p-2 text-sm"
            value={exceptionRationale}
            onChange={(event) => setExceptionRationale(event.target.value)}
          />
          <label className="block text-sm font-medium" htmlFor="merge-sources">
            Birleştirilecek kaynak kodları (en az 3, virgülle)
          </label>
          <input
            id="merge-sources"
            className="w-full rounded-lg border border-input bg-background p-2 text-sm"
            value={mergeSources}
            onChange={(event) => setMergeSources(event.target.value)}
          />
          <label className="block text-sm font-medium" htmlFor="extra-target">
            Ek hedef ders kodu
          </label>
          <input
            id="extra-target"
            className="w-full rounded-lg border border-input bg-background p-2 text-sm"
            value={extraTarget}
            onChange={(event) => setExtraTarget(event.target.value)}
          />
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
        <CardContent className="space-y-2">
          {detail.decisions.filter((row) => !row.undone_at).length === 0 ? (
            <StatePanel kind="empty" title="Henüz komisyon işlemi yok" />
          ) : (
            <ul className="text-sm">
              {detail.decisions
                .filter((row) => !row.undone_at)
                .map((row) => (
                  <li key={row.id}>
                    {row.target_course_code}: {row.outcome}
                    {row.exception_kind ? ` (${row.exception_kind})` : ""} — {row.rationale}
                    {row.ai_suggested ? " · AI kaydı reddedilir" : ""}
                  </li>
                ))}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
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
              <p className="text-sm">İncelemeyi kapatmak komisyon başkanındadır.</p>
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
