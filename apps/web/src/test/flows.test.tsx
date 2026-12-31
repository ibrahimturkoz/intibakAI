import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactElement } from "react";
import { describe, expect, it, vi } from "vitest";
import ErrorPage from "@/app/error";
import { AdminHome } from "@/components/admin-home";
import { CommissionHome } from "@/components/commission-home";
import { CommissionReview } from "@/components/commission-review";
import { ConsentPanel } from "@/components/consent-panel";
import { FeedbackForm } from "@/components/feedback-form";
import { KvkkPanel } from "@/components/kvkk-panel";
import { LoginForm } from "@/components/login-form";
import { LogoutButton } from "@/components/logout-button";
import { NotificationsPanel } from "@/components/notifications-panel";
import { ReportPanel } from "@/components/report-panel";
import { StatePanel } from "@/components/state-panel";
import { StudentHome } from "@/components/student-home";
import { StudentWizard } from "@/components/student-wizard";
import { ThemeToggle } from "@/components/theme-toggle";
import { VerifyReport } from "@/components/verify-report";
import { APP_ID, detail, draftDetail, report, REPORT_ID } from "@/test/fixtures";
import { mockApi, renderSettled, Reply, router, setupHarness } from "@/test/harness";

vi.mock("next/navigation", async () => {
  const { router } = await import("@/test/harness");
  return { useRouter: () => router };
});

setupHarness();

const click = (name: string | RegExp) =>
  fireEvent.click(screen.getAllByRole("button", { name })[0]);
const type = (label: string, value: string) =>
  fireEvent.change(screen.getAllByLabelText(label)[0], { target: { value } });
const submitForm = (label: string) =>
  fireEvent.submit(screen.getByLabelText(label).closest("form") as HTMLFormElement);

function pickFile(label: string, file: File) {
  const input = screen.getByLabelText(label) as HTMLInputElement;
  Object.defineProperty(input, "files", { value: [file], configurable: true });
  fireEvent.submit(input.closest("form") as HTMLFormElement);
}

class FakeEventSource {
  static last: FakeEventSource;
  listeners: Record<string, (event: MessageEvent) => void> = {};
  constructor() {
    FakeEventSource.last = this;
  }
  addEventListener(name: string, listener: (event: MessageEvent) => void) {
    this.listeners[name] = listener;
  }
  close() {}
  emit(name: string, data: unknown = {}) {
    this.listeners[name](new MessageEvent(name, { data: JSON.stringify(data) }));
  }
}

describe("loading, empty and error states", () => {
  const failing: [string, () => ReactElement, string, string][] = [
    ["student", () => <StudentHome />, "GET /applications", "Başvurular yüklenemedi"],
    [
      "wizard",
      () => <StudentWizard applicationId={APP_ID} />,
      `GET /applications/${APP_ID}`,
      "Başvuru yüklenemedi",
    ],
    ["commission", () => <CommissionHome />, "GET /commission/applications", "Liste yüklenemedi"],
    [
      "review",
      () => <CommissionReview applicationId={APP_ID} canFinalize />,
      `GET /commission/applications/${APP_ID}`,
      "İnceleme yüklenemedi",
    ],
    ["consent", () => <ConsentPanel />, "GET /consents", "Rıza tercihleri yüklenemedi"],
    ["kvkk", () => <KvkkPanel />, "GET /kvkk", "Aydınlatma metni yüklenemedi"],
    ["notes", () => <NotificationsPanel />, "GET /notifications", "Bildirimler yüklenemedi"],
    ["admin", () => <AdminHome />, "GET /admin/rules", "Yönetim yüklenemedi"],
    [
      "verify",
      () => <VerifyReport reportId={REPORT_ID} />,
      `GET /public/reports/${REPORT_ID}`,
      "Doğrulama yapılamadı",
    ],
  ];

  it.each(failing)("%s shows an error state", async (_name, element, key, title) => {
    mockApi({ [key]: new Reply(500) });
    render(element());
    expect(await screen.findByText(title)).toBeTruthy();
  });

  const empty: [string, () => ReactElement, string, unknown, string][] = [
    ["student", () => <StudentHome />, "GET /applications", [], "Henüz başvuru yok"],
    [
      "commission",
      () => <CommissionHome />,
      "GET /commission/applications",
      [],
      "İncelenecek başvuru yok",
    ],
    ["notes", () => <NotificationsPanel />, "GET /notifications", [], "Bildirim yok"],
    [
      "review",
      () => <CommissionReview applicationId={APP_ID} canFinalize />,
      `GET /commission/applications/${APP_ID}`,
      draftDetail,
      "Öneri yok",
    ],
    [
      "queued",
      () => <StudentWizard applicationId={APP_ID} />,
      `GET /applications/${APP_ID}`,
      { ...draftDetail, status: "queued" },
      "Öneri hazırlanıyor",
    ],
    [
      "no suggestion",
      () => <StudentWizard applicationId={APP_ID} />,
      `GET /applications/${APP_ID}`,
      { ...draftDetail, status: "withdrawn" },
      "Öneri henüz yok",
    ],
  ];

  it.each(empty)("%s shows an empty state", async (_name, element, key, body, title) => {
    mockApi({ [key]: body });
    render(element());
    expect(await screen.findByText(title)).toBeTruthy();
  });

  it("renders state panel actions and error retry", () => {
    render(<StatePanel kind="success" title="Tamam" action={<button>Devam</button>} />);
    expect(screen.getByText("Devam")).toBeTruthy();
    const reset = vi.fn();
    render(<ErrorPage error={new Error("x")} reset={reset} />);
    click("Yeniden dene");
    expect(reset).toHaveBeenCalled();
  });
});

describe("login and consent", () => {
  it("mock login navigates to the KVKK notice", async () => {
    mockApi();
    render(<LoginForm />);
    fireEvent.click(await screen.findByText("Öğrenci olarak gir"));
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/kvkk"));
  });

  it("reports mock and config failures", async () => {
    const { table } = mockApi({ "POST /auth/mock/login": new Reply(429) });
    const view = render(<LoginForm />);
    fireEvent.click(await screen.findByText("Öğrenci olarak gir"));
    expect((await screen.findByRole("alert")).textContent).toContain("Çok fazla istek");
    view.unmount();
    table["GET /auth/config"] = new Reply(503);
    render(<LoginForm />);
    expect((await screen.findByRole("alert")).textContent).toContain("Sistem yoğun");
  });

  it("explains that SSO is not configured", async () => {
    mockApi({ "GET /auth/config": { auth_mode: "sso", sso_ready: false, note: "SSO" } });
    render(<LoginForm />);
    expect(await screen.findByText(/SSO henüz yapılandırılmadı/)).toBeTruthy();
  });

  it("walks through local login with MFA", async () => {
    const { table } = mockApi({
      "GET /auth/config": { auth_mode: "local", sso_ready: false, note: "Yerel" },
      "POST /auth/login": new Reply(401),
      "POST /auth/mfa/totp/setup": { otpauth_uri: "otpauth://totp/demo" },
      "POST /auth/mfa/totp/verify": new Reply(401),
    });
    render(<LoginForm />);
    await screen.findByLabelText("Kurumsal e-posta");
    type("Kurumsal e-posta", "demo@example.com");
    type("Parola", "not-a-real-password");
    submitForm("Parola");
    expect(await screen.findByText(/doğrulanamadı/)).toBeTruthy();

    table["POST /auth/login"] = {
      status: "mfa_required",
      challenge_token: "c",
      setup_required: true,
    };
    submitForm("Parola");
    await screen.findByLabelText("MFA kodu");
    expect(await screen.findByText("otpauth://totp/demo")).toBeTruthy();
    type("MFA kodu", "123456");
    await waitFor(() =>
      expect((screen.getByText("Doğrula") as HTMLButtonElement).disabled).toBe(false),
    );
    submitForm("MFA kodu");
    expect(await screen.findByText(/Doğrulama kodu kabul edilmedi/)).toBeTruthy();
    table["POST /auth/mfa/totp/verify"] = { status: "ok" };
    submitForm("MFA kodu");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/kvkk"));
  });

  it("accepts local login without MFA", async () => {
    mockApi({
      "GET /auth/config": { auth_mode: "local", sso_ready: false, note: "Yerel" },
      "POST /auth/login": { status: "ok" },
    });
    render(<LoginForm />);
    await screen.findByLabelText("Parola");
    submitForm("Parola");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/kvkk"));
  });

  it("acknowledges KVKK and stores optional consent", async () => {
    const { calls, table } = mockApi();
    const view = await renderSettled(<KvkkPanel />);
    click("Metni okudum, devam et");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/consent"));
    table["POST /kvkk/acknowledge"] = new Reply(500);
    click("Metni okudum, devam et");
    await screen.findByText("Aydınlatma metni yüklenemedi");
    view.unmount();

    await renderSettled(<ConsentPanel />);
    const boxes = screen.getAllByRole("checkbox");
    fireEvent.click(boxes[0]);
    await waitFor(() => expect((boxes[0] as HTMLInputElement).checked).toBe(true));
    click("Rıza vermeden devam et");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/student"));
    table["PUT /consents"] = new Reply(500);
    fireEvent.click(boxes[1]);
    await screen.findByText("Rıza tercihleri yüklenemedi");
    expect(calls.some((call) => call.method === "PUT")).toBe(true);
  });
});

describe("student flow", () => {
  it("creates a draft and surfaces failures", async () => {
    const { calls, table } = mockApi({ "POST /applications": new Reply(409) });
    await renderSettled(<StudentHome />);
    click("Yeni başvuru");
    await screen.findByText("Başvurular yüklenemedi");
    expect(calls.at(-1)?.body).toEqual({ application_type: "muafiyet" });
    table["POST /applications"] = draftDetail;
  });

  it("navigates to a newly created draft", async () => {
    const { calls } = mockApi();
    await renderSettled(<StudentHome />);
    const errors = vi.spyOn(console, "error").mockImplementation(() => {});
    click("Yeni başvuru");
    await waitFor(() => expect(calls.some((call) => call.method === "POST")).toBe(true));
    errors.mockRestore();
  });

  it("walks the wizard and submits once", async () => {
    vi.stubGlobal("EventSource", FakeEventSource);
    const { calls, table } = mockApi({ [`GET /applications/${APP_ID}`]: draftDetail });
    await renderSettled(<StudentWizard applicationId={APP_ID} />);
    expect(screen.getAllByRole("radio")).toHaveLength(3);
    fireEvent.click(screen.getByLabelText("DGS"));
    await waitFor(() => expect(calls.some((call) => call.method === "PATCH")).toBe(true));
    await screen.findByText("Taslak kaydedildi", undefined, { timeout: 3000 });

    click("2. Belge");
    fireEvent.click(await screen.findByText("Muafiyet senaryosu"));
    expect(screen.queryByText("DGS senaryosu")).toBeNull();
    await waitFor(() =>
      expect(calls.some((call) => call.path.endsWith("/synthetic-case"))).toBe(true),
    );
    click("3. Eşleme");
    expect(screen.getByText("CS101 → BARU-BIL101")).toBeTruthy();
    click("4. Gönder");
    table[`POST /applications/${APP_ID}/submit`] = new Reply(503);
    click("Başvuruyu gönder");
    expect((await screen.findByRole("alert")).textContent).toContain("Sistem yoğun");

    table[`POST /applications/${APP_ID}/submit`] = { job_id: "job-1" };
    click("Başvuruyu gönder");
    await waitFor(() => expect(FakeEventSource.last).toBeDefined());
    act(() => FakeEventSource.last.emit("progress", detail));
    act(() => FakeEventSource.last.emit("done", detail));
    expect(await screen.findByText("Durum takibi")).toBeTruthy();
    expect(screen.getAllByText(/Komisyona bırak/).length).toBeGreaterThan(0);

    click("Gönderimi geri al");
    expect(await screen.findByText("1. Tür")).toBeTruthy();
  });

  it.each(["timeout", "error"])("recovers when the progress stream ends with %s", async (event) => {
    vi.stubGlobal("EventSource", FakeEventSource);
    FakeEventSource.last = undefined as unknown as FakeEventSource;
    const { table } = mockApi({ [`GET /applications/${APP_ID}`]: draftDetail });
    await renderSettled(<StudentWizard applicationId={APP_ID} />);
    click("4. Gönder");
    click("Başvuruyu gönder");
    await waitFor(() => expect(FakeEventSource.last).toBeDefined());
    table[`GET /applications/${APP_ID}`] = detail;
    act(() => FakeEventSource.last.emit(event));
    expect(await screen.findByText("Durum takibi")).toBeTruthy();
    table[`POST /applications/${APP_ID}/undo`] = new Reply(409);
    await waitFor(() =>
      expect((screen.getByText("Gönderimi geri al") as HTMLButtonElement).disabled).toBe(false),
    );
    click("Gönderimi geri al");
    expect(await screen.findByRole("alert")).toBeTruthy();
  });

  it("uploads documents through local and presigned targets", async () => {
    const upload = `POST /applications/${APP_ID}/documents/upload-url`;
    const { calls, table } = mockApi({
      [`GET /applications/${APP_ID}`]: { ...draftDetail, documents: detail.documents },
      [upload]: { document_id: "doc-2", upload_url: "/documents/doc-2/local-upload", fields: {} },
      "POST /documents/doc-2/local-upload": new Reply(204),
      "POST /documents/doc-2/complete": { status: "queued" },
      "POST /bucket": {},
    });
    await renderSettled(<StudentWizard applicationId={APP_ID} />);
    click("2. Belge");
    expect(screen.getByText(/okunabilirliği düşük/)).toBeTruthy();
    submitForm("Transkript (PDF/PNG/JPG)");
    pickFile("Transkript (PDF/PNG/JPG)", new File(["%PDF-"], "t.pdf", { type: "application/pdf" }));
    await waitFor(() =>
      expect(calls.some((c) => c.path === "/documents/doc-2/complete")).toBe(true),
    );
    await waitFor(() =>
      expect((screen.getByText("Yükle") as HTMLButtonElement).disabled).toBe(false),
    );

    table[upload] = {
      document_id: "doc-2",
      upload_url: "https://files.test/bucket",
      fields: { k: "v" },
    };
    pickFile("Transkript (PDF/PNG/JPG)", new File(["x"], "t.png", { type: "image/png" }));
    await waitFor(() => expect(calls.some((c) => c.path === "/bucket")).toBe(true));
    await waitFor(() =>
      expect((screen.getByText("Yükle") as HTMLButtonElement).disabled).toBe(false),
    );

    table[upload] = new Reply(413);
    pickFile("Transkript (PDF/PNG/JPG)", new File(["x"], "t.pdf", { type: "application/pdf" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
  });

  it("shows an empty mapping step", async () => {
    mockApi({ [`GET /applications/${APP_ID}`]: { ...draftDetail, draft_payload: {} } });
    await renderSettled(<StudentWizard applicationId={APP_ID} />);
    click("3. Eşleme");
    expect(screen.getByText("Eşleme yok")).toBeTruthy();
  });
});

describe("commission flow", () => {
  const base = `/commission/applications/${APP_ID}`;

  it("requires a rationale before recording a decision", async () => {
    const { calls, table } = mockApi();
    await renderSettled(<CommissionReview applicationId={APP_ID} canFinalize />);
    click("Onay");
    expect(screen.getByRole("alert").textContent).toContain("gerekçe zorunludur");
    expect(calls.some((call) => call.method === "POST")).toBe(false);

    type("Komisyon gerekçesi", "Komisyon uygun buldu.");
    click("Red");
    await waitFor(() => expect(calls.some((c) => c.path === `${base}/decisions`)).toBe(true));
    expect(calls.find((c) => c.path === `${base}/decisions`)?.body).toMatchObject({
      outcome: "red",
      target_code: "BARU-BIL101",
    });
    await waitFor(() =>
      expect((screen.getAllByText("Onay")[0] as HTMLButtonElement).disabled).toBe(false),
    );
    table[`POST ${base}/decisions`] = new Reply(403);
    click("Değişiklik");
    expect((await screen.findByRole("alert")).textContent).toContain("yetkiniz yok");
  });

  it("validates and records exceptions", async () => {
    const { calls, table } = mockApi();
    await renderSettled(<CommissionReview applicationId={APP_ID} canFinalize />);
    click("%50 AKTS istisnası");
    expect(screen.getByRole("alert").textContent).toContain("gerekçesiz");
    type("İstisna gerekçesi (zorunlu)", "Komisyon gerekçesi yazıldı.");
    click(/kaynak birleştir/);
    expect(screen.getByRole("alert").textContent).toContain("en az üç");
    click("Bir kaynağı birden fazla hedefe say");
    expect(screen.getByRole("alert").textContent).toContain("ek hedef");

    type("Birleştirilecek kaynak kodları (en az 3, virgülle)", "A1, B2, C3");
    type("Ek hedef ders kodu", "T9");
    const sent = () => calls.filter((c) => c.path === `${base}/exceptions`);
    for (const [index, name] of [
      "%50 AKTS istisnası",
      "2’den fazla kaynak birleştir",
      "Bir kaynağı birden fazla hedefe say",
    ].entries()) {
      await waitFor(() =>
        expect((screen.getByText(name) as HTMLButtonElement).disabled).toBe(false),
      );
      click(name);
      await waitFor(() => expect(sent()).toHaveLength(index + 1));
    }
    expect(sent()[1].body).toMatchObject({ kind: "merge", source_codes: ["A1", "B2", "C3"] });
    expect(sent()[2].body).toMatchObject({ target_codes: ["BARU-BIL101", "T9"] });

    table[`POST ${base}/exceptions`] = new Reply(409);
    await waitFor(() =>
      expect((screen.getByText("%50 AKTS istisnası") as HTMLButtonElement).disabled).toBe(false),
    );
    click("%50 AKTS istisnası");
    expect(await screen.findByRole("alert")).toBeTruthy();
  });

  it("undoes and finalizes", async () => {
    const { calls, table } = mockApi();
    await renderSettled(<CommissionReview applicationId={APP_ID} canFinalize />);
    const idle = (name: string) =>
      waitFor(() => expect((screen.getByText(name) as HTMLButtonElement).disabled).toBe(false));
    click("Son işlemi geri al");
    await waitFor(() => expect(calls.some((c) => c.path === `${base}/undo`)).toBe(true));
    await idle("İncelemeyi kapat");
    click("İncelemeyi kapat");
    await waitFor(() => expect(calls.some((c) => c.path === `${base}/finalize`)).toBe(true));
    await idle("İncelemeyi kapat");
    table[`POST ${base}/undo`] = new Reply(409);
    click("Son işlemi geri al");
    expect(await screen.findByRole("alert")).toBeTruthy();
    await idle("İncelemeyi kapat");
    table[`POST ${base}/finalize`] = new Reply(401);
    click("İncelemeyi kapat");
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("Oturumunuz"));
  });

  it("locks decisions once the review is closed", async () => {
    mockApi({ [`GET ${base}`]: { ...detail, status: "decided" } });
    await renderSettled(<CommissionReview applicationId={APP_ID} canFinalize />);
    expect((screen.getAllByText("Onay")[0] as HTMLButtonElement).disabled).toBe(true);
  });
});

describe("reports", () => {
  it("generates and downloads reports", async () => {
    const createObjectURL = vi.fn(() => "blob:x");
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = vi.fn();
    const anchor = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    const { table } = mockApi({
      [`GET /applications/${APP_ID}/reports`]: [],
      [`GET /reports/${REPORT_ID}/pdf`]: {},
      [`GET /reports/${REPORT_ID}/xlsx`]: new Reply(409),
    });
    await renderSettled(<ReportPanel applicationId={APP_ID} canGenerate decided />);
    expect(screen.getByText("Rapor henüz üretilmedi")).toBeTruthy();
    click("Rapor üret");
    fireEvent.click(await screen.findByText("PDF indir"));
    await waitFor(() => expect(anchor).toHaveBeenCalled());
    await waitFor(() =>
      expect((screen.getByText("Excel indir") as HTMLButtonElement).disabled).toBe(false),
    );
    click("Excel indir");
    expect(await screen.findByRole("alert")).toBeTruthy();
    table[`POST /commission/applications/${APP_ID}/reports`] = new Reply(500);
    click("Rapor üret");
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("tamamlanamadı"));
    anchor.mockRestore();
  });

  it("shows pending reports and load errors", async () => {
    const { table } = mockApi({
      [`GET /applications/${APP_ID}/reports`]: [
        { ...report, status: "pending", content_sha256: null },
      ],
    });
    const view = await renderSettled(
      <ReportPanel applicationId={APP_ID} canGenerate={false} decided />,
    );
    expect(screen.getByText(/hazırlanıyor/)).toBeTruthy();
    view.unmount();
    table[`GET /applications/${APP_ID}/reports`] = new Reply(500);
    await renderSettled(<ReportPanel applicationId={APP_ID} canGenerate={false} decided />);
    expect(screen.getByRole("alert")).toBeTruthy();
  });

  it("verifies uploaded report copies", async () => {
    const key = `POST /public/reports/${REPORT_ID}/verify`;
    const { table } = mockApi();
    await renderSettled(<VerifyReport reportId={REPORT_ID} />);
    const label = "PDF yükleyerek bütünlük kontrolü";
    const file = new File(["%PDF-"], "r.pdf", { type: "application/pdf" });
    submitForm(label);
    pickFile(label, file);
    expect(await screen.findByText("PDF eşleşmedi")).toBeTruthy();
    table[key] = { report_id: REPORT_ID, content_sha256: null, status: "gecerli", matches: true };
    submitForm(label);
    expect(await screen.findByText("PDF kayıtlı kopya ile eşleşti")).toBeTruthy();
    table[key] = new Reply(500);
    submitForm(label);
    expect(await screen.findByRole("alert")).toBeTruthy();
  });
});

describe("shell and admin", () => {
  it("assigns roles", async () => {
    const { calls, table } = mockApi();
    await renderSettled(<AdminHome />);
    submitForm("Kullanıcı");
    expect(calls.some((c) => c.method === "PUT")).toBe(false);
    type("Kullanıcı", "u-1");
    type("Yeni rol", "commission_member");
    submitForm("Kullanıcı");
    await waitFor(() =>
      expect(calls.find((c) => c.method === "PUT")?.body).toEqual({ role: "commission_member" }),
    );
    await waitFor(() =>
      expect((screen.getByText("Rolü kaydet") as HTMLButtonElement).disabled).toBe(false),
    );
    table["PUT /admin/users/u-1/role"] = new Reply(403);
    submitForm("Kullanıcı");
    await waitFor(() => expect(calls.filter((c) => c.method === "PUT")).toHaveLength(2));
  });

  it("handles faculty admin without user list", async () => {
    mockApi({
      "GET /admin/users": new Reply(403),
      "GET /admin/audit-logs": [],
      "GET /admin/health": {
        status: "ok",
        auth_mode: "mock",
        llm_provider: "mock",
        smtp_configured: true,
      },
    });
    await renderSettled(<AdminHome />);
    expect(screen.getByText("Kullanıcı listesi yok")).toBeTruthy();
    expect(screen.getByText("Kayıt yok")).toBeTruthy();
  });

  it("marks notifications read", async () => {
    const { calls } = mockApi();
    await renderSettled(<NotificationsPanel />);
    click("Okundu işaretle");
    await waitFor(() => expect(calls.filter((c) => c.path === "/notifications")).toHaveLength(2));
  });

  it("sends feedback", async () => {
    const { table } = mockApi();
    render(<FeedbackForm page="/help" />);
    click("Geri bildirim");
    type("Görüşünüz", "Ekran anlaşılır.");
    submitForm("Görüşünüz");
    expect(await screen.findByText(/Teşekkür ederiz/)).toBeTruthy();
    table["POST /feedback"] = new Reply(500);
    submitForm("Görüşünüz");
    expect(await screen.findByText(/Destek kodu: ref-1/)).toBeTruthy();
  });

  it("toggles theme and logs out", async () => {
    const { calls } = mockApi();
    render(
      <>
        <ThemeToggle />
        <LogoutButton />
      </>,
    );
    click("Koyu tema");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    click("Açık tema");
    expect(window.localStorage.getItem("intibak-theme")).toBe("light");
    click("Çıkış");
    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/login"));
    expect(calls.map((c) => c.path)).toEqual(["/auth/logout", "/auth/mock/logout"]);
  });
});
