export const AI_DISCLAIMER = "AI önerisi, nihai karar komisyonundur";
export const ADVISORY_NOTICE = "AI yalnız öneri üretir, nihai karar komisyonundur";

export const TYPE_LABELS: Record<string, string> = {
  muafiyet: "Ders muafiyeti",
  dgs: "DGS",
  yatay_gecis: "Yatay geçiş",
};

export const STATUS_LABELS: Record<string, string> = {
  draft: "Taslak",
  submitted: "Gönderildi",
  queued: "Sıraya alındı",
  processing: "Ön inceleme hazırlanıyor",
  in_review: "Komisyon inceliyor",
  awaiting_commission: "Komisyon kararı bekleniyor",
  decided: "Komisyon işlemi kaydedildi",
  withdrawn: "Geri çekildi",
};

export const DISPOSITION_LABELS: Record<string, string> = {
  muaf_onerisi: "Muafiyet önerisi",
  ret_onerisi: "Ret önerisi",
  komisyona_birak: "Komisyona bırak",
};

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

export function typeLabel(kind: string): string {
  return TYPE_LABELS[kind] ?? kind;
}

export function dispositionLabel(value: string): string {
  return DISPOSITION_LABELS[value] ?? value;
}
