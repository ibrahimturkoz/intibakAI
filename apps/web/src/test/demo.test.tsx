import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/app-shell";
import { DemoBar } from "@/components/demo-bar";
import { StudentWizard } from "@/components/student-wizard";
import { APP_ID, draftDetail } from "@/test/fixtures";
import { axeViolations, mockApi, renderSettled, Reply, setupHarness } from "@/test/harness";

vi.mock("next/navigation", async () => {
  const { router } = await import("@/test/harness");
  return { useRouter: () => router };
});

setupHarness();

describe("demo mode", () => {
  it("shows the banner only in demo mode", async () => {
    const plain = render(<AppShell user={null}>içerik</AppShell>);
    expect(screen.queryByText("Demo – sentetik veri.")).toBeNull();
    plain.unmount();
    const { container } = render(
      <AppShell user={null} demo>
        içerik
      </AppShell>,
    );
    expect(screen.getByText("Demo – sentetik veri.")).toBeTruthy();
    expect(screen.getByText("AI yalnız öneri üretir, nihai karar komisyonundur.")).toBeTruthy();
    expect(await axeViolations(container)).toEqual([]);
  });

  it("switches roles in one click", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { ...window.location, assign });
    const { calls } = mockApi({
      "POST /auth/mock/logout": new Reply(204),
      "POST /auth/mock/login": { role: "commission_chair" },
    });
    render(<DemoBar currentRole="student" />);
    expect(screen.getByRole("button", { name: "Öğrenci" }).getAttribute("aria-pressed")).toBe(
      "true",
    );
    fireEvent.click(screen.getByRole("button", { name: "Komisyon" }));
    expect(screen.getByText("Geçiliyor…")).toBeTruthy();
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/commission"));
    expect(calls.map((call) => call.path)).toEqual(["/auth/mock/logout", "/auth/mock/login"]);
  });

  it("reports a failed role switch", async () => {
    mockApi({ "POST /auth/mock/login": new Reply(500) });
    render(<DemoBar currentRole={null} />);
    fireEvent.click(screen.getByRole("button", { name: "Yönetici" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Yönetici" })).toBeTruthy();
  });

  it("replaces document upload with synthetic scenarios", async () => {
    mockApi({
      [`GET /applications/${APP_ID}`]: {
        ...draftDetail,
        draft_payload: { ...draftDetail.draft_payload, case_id: "synth-muafiyet-ok" },
      },
      "GET /synthetic/cases": {
        uploads_enabled: false,
        cases: [
          { case_id: "synth-muafiyet-ok", application_type: "muafiyet", label: "Senaryo A" },
          { case_id: "synth-ambiguous", application_type: "muafiyet", label: "Senaryo B" },
        ],
      },
    });
    await renderSettled(<StudentWizard applicationId={APP_ID} />);
    fireEvent.click(screen.getByRole("button", { name: "2. Belge" }));
    expect(await screen.findByText(/belge yükleme kapalıdır/)).toBeTruthy();
    expect(screen.queryByLabelText("Transkript (PDF/PNG/JPG)")).toBeNull();
    expect(screen.getByRole("button", { name: "Senaryo A" }).getAttribute("aria-pressed")).toBe(
      "true",
    );
  });
});
