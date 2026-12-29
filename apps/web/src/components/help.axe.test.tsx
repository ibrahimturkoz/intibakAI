import { render } from "@testing-library/react";
import axe from "axe-core";
import { describe, expect, it } from "vitest";
import HelpPage from "@/app/help/page";
import NotFound from "@/app/not-found";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { StatePanel } from "@/components/state-panel";
import { ReportPanel } from "@/components/report-panel";
import { VerifyReport } from "@/components/verify-report";

async function seriousViolations(container: Element) {
  const results = await axe.run(container);
  return results.violations.filter(
    (item) => item.impact === "serious" || item.impact === "critical",
  );
}

describe("accessibility", () => {
  it("help page has no serious axe violations", async () => {
    const { container } = render(<HelpPage />);
    expect(await seriousViolations(container)).toEqual([]);
  });

  it("disclaimer is visible text", async () => {
    const { getByRole } = render(<AiDisclaimer />);
    expect(getByRole("note").textContent).toContain("nihai karar komisyonundur");
    const { container } = render(<AiDisclaimer />);
    expect(await seriousViolations(container)).toEqual([]);
  });

  it("state panels and not-found have no serious axe violations", async () => {
    const empty = render(<StatePanel kind="empty" title="Kayıt yok" detail="Liste boş." />);
    expect(await seriousViolations(empty.container)).toEqual([]);
    empty.unmount();

    const error = render(
      <StatePanel kind="error" title="Yüklenemedi" detail="Yeniden deneyin." reference="abc" />,
    );
    expect(await seriousViolations(error.container)).toEqual([]);
    error.unmount();

    const missing = render(<NotFound />);
    expect(await seriousViolations(missing.container)).toEqual([]);
  });

  it("verify page loading state has no serious axe violations", async () => {
    const { container } = render(<VerifyReport reportId="00000000-0000-0000-0000-000000000001" />);
    expect(await seriousViolations(container)).toEqual([]);
  });

  it("report panel empty state has no serious axe violations", async () => {
    const { container } = render(
      <ReportPanel
        applicationId="00000000-0000-0000-0000-000000000001"
        canGenerate
        decided={false}
      />,
    );
    expect(await seriousViolations(container)).toEqual([]);
  });
});
