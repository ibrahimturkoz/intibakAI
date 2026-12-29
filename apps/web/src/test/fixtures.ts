/** Synthetic API fixtures for UI regression tests. No real personal data. */

export const APP_ID = "00000000-0000-4000-8000-000000000001";
export const REPORT_ID = "00000000-0000-4000-8000-000000000002";

export const summary = {
  id: APP_ID,
  application_type: "muafiyet",
  status: "awaiting_commission",
  missing_docs: true,
};

export const recommendationItem = {
  source_codes: ["CS101"],
  target_code: "BARU-BIL101",
  disposition: "komisyona_birak",
  rationale: "Onayli Turkce icerik yok; karar komisyonda.",
  flags: ["eksik_evrak", "elle_kontrol"],
  sources: [{ document_id: "synth-c-en", page: 1, excerpt: "english syllabus" }],
  signals: { combined: 0.95, weekly_topics: 1, learning_outcomes: 1 },
  grade: {
    raw: "BB",
    table: "yok_four_to_hundred",
    converted_letter: "BB",
    converted_hundred: 76.67,
  },
};

export const detail = {
  id: APP_ID,
  application_type: "muafiyet",
  status: "awaiting_commission",
  missing_docs: true,
  next_step: "Ön inceleme komisyonda. Yapay zeka önerisi karar değildir.",
  draft_payload: {
    source_courses: [
      { code: "CS101", name: "Introduction to Programming", ects: 6, grade_raw: "BB" },
    ],
    target_courses: [{ code: "BARU-BIL101", name: "Programlamaya Giriş", ects: 6 }],
    requested_maps: [{ source_codes: ["CS101"], target_code: "BARU-BIL101" }],
  },
  recommendation: {
    kind: "oneri",
    commission_status: "komisyon karari bekleniyor",
    summary: "muafiyet basvurusu icin 1 oneri uretildi. Cikti oneridir.",
    items: [
      recommendationItem,
      {
        ...recommendationItem,
        target_code: "BARU-BIL102",
        disposition: "muaf_onerisi",
        flags: [],
      },
    ],
    flags: ["eksik_evrak"],
  },
  documents: [
    {
      id: "doc-1",
      status: "processed",
      progress: 100,
      readability_level: "poor",
      readability_score: 0.4,
      needs_review: true,
    },
  ],
  decisions: [] as {
    id: string;
    outcome: string;
    rationale: string | null;
    target_course_code: string;
    exception_kind: string | null;
    undone_at: string | null;
    ai_suggested: boolean;
  }[],
};

export const draftDetail = {
  ...detail,
  status: "draft",
  missing_docs: false,
  next_step: "Taslağı tamamlayıp gönderin. Açık rıza gerekmez.",
  recommendation: null,
  documents: [],
};

export const decidedDetail = {
  ...detail,
  status: "decided",
  decisions: [
    {
      id: "d-1",
      outcome: "onay",
      rationale: "Komisyon uygun buldu.",
      target_course_code: "BARU-BIL101",
      exception_kind: null,
      undone_at: null,
      ai_suggested: false,
    },
    {
      id: "d-2",
      outcome: "istisna",
      rationale: "YK istisnası kaydedildi.",
      target_course_code: "BARU-BIL101",
      exception_kind: "ects_cap",
      undone_at: null,
      ai_suggested: false,
    },
  ],
};

export const report = {
  id: REPORT_ID,
  version: 1,
  status: "ready",
  content_sha256: "a".repeat(64),
  copy_scope: "system_copy",
};

export const routes: Record<string, unknown> = {
  "GET /auth/config": { auth_mode: "mock", sso_ready: false, note: "Geliştirme girişi açık." },
  "GET /auth/me": { subject: "mock:student", role: "student", display_name: "Demo Öğrenci" },
  "POST /auth/mock/login": { role: "student" },
  "GET /kvkk": {
    status: "taslak",
    title: "KVKK aydınlatma metni",
    body: "İşleme dayanağı açık rıza değildir.",
    legal_basis_label: "Kanun / hukuki yükümlülük / öğrencinin hakkı",
    approval: "Hukuk onayı bekleniyor.",
  },
  "POST /kvkk/acknowledge": { status: "ok" },
  "GET /consents": {
    required_for_application: false,
    purposes: { pilot_metrics: false, notifications: false },
  },
  "PUT /consents": {
    required_for_application: false,
    purposes: { pilot_metrics: true, notifications: false },
  },
  "GET /applications": [summary],
  "POST /applications": draftDetail,
  [`GET /applications/${APP_ID}`]: detail,
  [`PATCH /applications/${APP_ID}`]: draftDetail,
  [`POST /applications/${APP_ID}/synthetic-case`]: draftDetail,
  [`POST /applications/${APP_ID}/submit`]: {
    job_id: "job-1",
    application_id: APP_ID,
    status: "queued",
  },
  [`POST /applications/${APP_ID}/undo`]: draftDetail,
  [`GET /applications/${APP_ID}/reports`]: [report],
  "GET /synthetic/cases": {
    cases: [
      { case_id: "synth-muafiyet-ok", application_type: "muafiyet", label: "Muafiyet senaryosu" },
      { case_id: "synth-dgs-ok", application_type: "dgs", label: "DGS senaryosu" },
    ],
  },
  "GET /commission/applications": [summary],
  [`GET /commission/applications/${APP_ID}`]: detail,
  [`POST /commission/applications/${APP_ID}/decisions`]: { id: "d-1" },
  [`POST /commission/applications/${APP_ID}/exceptions`]: { id: "d-2" },
  [`POST /commission/applications/${APP_ID}/undo`]: detail,
  [`POST /commission/applications/${APP_ID}/finalize`]: decidedDetail,
  [`POST /commission/applications/${APP_ID}/reports`]: report,
  [`GET /public/reports/${REPORT_ID}`]: {
    report_id: REPORT_ID,
    content_sha256: "a".repeat(64),
    status: "gecerli",
  },
  [`POST /public/reports/${REPORT_ID}/verify`]: {
    report_id: REPORT_ID,
    content_sha256: "a".repeat(64),
    status: "gecersiz",
    matches: false,
  },
  "GET /notifications": [
    { id: "n-1", title: "Öneri hazır", body: "Nihai karar komisyonundur.", read_at: null },
    { id: "n-2", title: "Sıraya alındı", body: "Ön inceleme kuyrukta.", read_at: "2026-12-01" },
  ],
  "POST /notifications/n-1/read": { status: "read" },
  "POST /feedback": { status: "ok" },
  "GET /admin/users": [
    { id: "u-1", email: "demo@example.com", role: "student", display_name: "Demo Öğrenci" },
  ],
  "PUT /admin/users/u-1/role": { status: "ok" },
  "GET /admin/rules": {
    yaml_version: "1.0.1",
    stored: [{ code: "R-EVAL-04", version: 1, title: "AKTS tavanı" }],
  },
  "GET /admin/audit-logs": [
    {
      id: "a-1",
      created_at: "2026-12-01T10:00:00Z",
      action: "application.created",
      resource_type: "application",
    },
  ],
  "GET /admin/health": {
    status: "ok",
    auth_mode: "mock",
    llm_provider: "mock",
    smtp_configured: false,
    synthetic_ui: true,
  },
};
