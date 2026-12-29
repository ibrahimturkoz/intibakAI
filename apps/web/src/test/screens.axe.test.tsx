import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactElement } from "react";
import { describe, expect, it, vi } from "vitest";
import ErrorPage from "@/app/error";
import HelpPage from "@/app/help/page";
import Loading from "@/app/loading";
import NotFound from "@/app/not-found";
import { AdminHome } from "@/components/admin-home";
import { AppShell } from "@/components/app-shell";
import { CommissionHome } from "@/components/commission-home";
import { CommissionReview } from "@/components/commission-review";
import { ConsentPanel } from "@/components/consent-panel";
import { KvkkPanel } from "@/components/kvkk-panel";
import { LoginForm } from "@/components/login-form";
import { NotificationsPanel } from "@/components/notifications-panel";
import { StudentHome } from "@/components/student-home";
import { StudentWizard } from "@/components/student-wizard";
import { VerifyReport } from "@/components/verify-report";
import { APP_ID, decidedDetail, draftDetail, REPORT_ID } from "@/test/fixtures";
import {
  axeViolations,
  type Handler,
  mockApi,
  outline,
  renderSettled,
  setupHarness,
} from "@/test/harness";

vi.mock("next/navigation", async () => {
  const { router } = await import("@/test/harness");
  return { useRouter: () => router };
});

setupHarness();

const student = { subject: "mock:student", role: "student", display_name: "Demo Öğrenci" };
const chair = { subject: "mock:chair", role: "commission_chair", display_name: "Demo Başkan" };
const admin = { subject: "mock:admin", role: "system_admin", display_name: "Demo Yönetici" };

type Screen = {
  name: string;
  element: () => ReactElement;
  api?: Record<string, Handler>;
  ready?: string;
};

const screens: Screen[] = [
  {
    name: "login-mock",
    element: () => (
      <AppShell user={null}>
        <LoginForm />
      </AppShell>
    ),
    ready: "Öğrenci olarak gir",
  },
  {
    name: "login-local",
    element: () => <LoginForm />,
    api: { "GET /auth/config": { auth_mode: "local", sso_ready: false, note: "E-posta girişi." } },
    ready: "Kurumsal e-posta",
  },
  {
    name: "kvkk",
    element: () => (
      <AppShell user={student}>
        <KvkkPanel />
      </AppShell>
    ),
  },
  { name: "consent", element: () => <ConsentPanel /> },
  {
    name: "student-home",
    element: () => (
      <AppShell user={student}>
        <StudentHome />
      </AppShell>
    ),
  },
  {
    name: "student-wizard-draft",
    element: () => <StudentWizard applicationId={APP_ID} />,
    api: { [`GET /applications/${APP_ID}`]: draftDetail },
  },
  { name: "student-wizard-status", element: () => <StudentWizard applicationId={APP_ID} /> },
  {
    name: "student-wizard-decided",
    element: () => <StudentWizard applicationId={APP_ID} />,
    api: { [`GET /applications/${APP_ID}`]: decidedDetail },
    ready: "PDF indir",
  },
  {
    name: "commission-home",
    element: () => (
      <AppShell user={chair}>
        <CommissionHome />
      </AppShell>
    ),
  },
  {
    name: "commission-review",
    element: () => <CommissionReview applicationId={APP_ID} canFinalize />,
  },
  {
    name: "commission-review-decided",
    element: () => <CommissionReview applicationId={APP_ID} canFinalize={false} />,
    api: { [`GET /commission/applications/${APP_ID}`]: decidedDetail },
    ready: "PDF indir",
  },
  {
    name: "admin",
    element: () => (
      <AppShell user={admin}>
        <AdminHome />
      </AppShell>
    ),
  },
  { name: "notifications", element: () => <NotificationsPanel /> },
  { name: "verify-report", element: () => <VerifyReport reportId={REPORT_ID} /> },
  { name: "help", element: () => <HelpPage /> },
  { name: "not-found", element: () => <NotFound /> },
  {
    name: "error",
    element: () => (
      <AppShell user={null}>
        <ErrorPage error={Object.assign(new Error("x"), { digest: "abc" })} reset={() => {}} />
      </AppShell>
    ),
  },
];

async function mount(item: Screen) {
  mockApi(item.api);
  const view = await renderSettled(item.element());
  if (item.ready) await screen.findByText(item.ready);
  return view;
}

describe("Faz 07 screens: accessibility", () => {
  it.each(screens)("$name has no WCAG A/AA violations", async (item) => {
    const { container } = await mount(item);
    expect(await axeViolations(container)).toEqual([]);
  });

  it("wizard steps and feedback form stay accessible", async () => {
    mockApi({ [`GET /applications/${APP_ID}`]: draftDetail });
    const { container } = await renderSettled(
      <AppShell user={student}>
        <StudentWizard applicationId={APP_ID} />
      </AppShell>,
    );
    fireEvent.click(screen.getByText("Geri bildirim"));
    for (const step of ["2. Belge", "3. Eşleme", "4. Gönder"]) {
      fireEvent.click(screen.getByText(step));
      await waitFor(() => expect(container.querySelector('[aria-busy="true"]')).toBeNull());
      expect(await axeViolations(container)).toEqual([]);
    }
  });

  it("loading state is announced", async () => {
    const { container } = render(<Loading />);
    expect(container.querySelector('[aria-busy="true"]')).not.toBeNull();
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe("Faz 07 screens: visual structure regression", () => {
  it.each(screens)("$name matches its baseline", async (item) => {
    const { container } = await mount(item);
    await expect(outline(container).join("\n") + "\n").toMatchFileSnapshot(
      `./__visual__/${item.name}.txt`,
    );
  });
});
