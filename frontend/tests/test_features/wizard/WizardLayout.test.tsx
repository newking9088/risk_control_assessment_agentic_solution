import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const { step } = vi.hoisted(() => ({
  step: (name: string) => ({
    [name]: function Step({ onValidChange }: { onValidChange: (valid: boolean) => void }) {
      useEffect(() => onValidChange(true), [onValidChange]);
      return null;
    },
  }),
}));

vi.mock("@/lib/api", () => ({ api: { get: vi.fn(), patch: vi.fn() } }));
vi.mock("@/lib/auth", () => ({ getSession: vi.fn().mockResolvedValue(null) }));
vi.mock("@/features/wizard/TopNav", () => ({ TopNav: () => null }));
vi.mock("@/features/chat/ChatWidget", () => ({ ChatWidget: () => null }));
vi.mock("@/features/wizard/steps/StepPreparation", () => step("StepPreparation"));
vi.mock("@/features/wizard/steps/StepQuestionnaire", () => step("StepQuestionnaire"));
vi.mock("@/features/wizard/steps/StepIdentifyRisks", () => step("StepIdentifyRisks"));
vi.mock("@/features/wizard/steps/StepInherentRisk", () => step("StepInherentRisk"));
vi.mock("@/features/wizard/steps/StepEvaluateControls", () => step("StepEvaluateControls"));
vi.mock("@/features/wizard/steps/StepResidualRisk", () => step("StepResidualRisk"));
vi.mock("@/features/wizard/steps/StepSummary", () => step("StepSummary"));

import { api } from "@/lib/api";
import { WizardLayout } from "@/features/wizard/WizardLayout";

const patch = api.patch as ReturnType<typeof vi.fn>;

function open(currentStep: number) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <WizardLayout assessmentId="a1" currentStep={currentStep} />
    </QueryClientProvider>
  );
}

describe("WizardLayout: the saved status", () => {
  beforeEach(() => {
    patch.mockReset().mockResolvedValue({ json: () => Promise.resolve({}) });
    // Late evening in the Americas is already the next day in UTC.
    vi.useFakeTimers({ toFake: ["Date"], now: new Date(2027, 0, 5, 23, 30) });
  });
  afterEach(() => vi.useRealTimers());

  it("is in progress after the first step", async () => {
    open(1);
    fireEvent.click(screen.getByText("Continue →"));
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith("/api/v1/assessments/a1", {
        current_step: 2,
        status: "in_progress",
      })
    );
  });

  it("is complete, with an end date, at the last step", async () => {
    open(6);
    fireEvent.click(screen.getByText("Continue →"));
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith("/api/v1/assessments/a1", {
        current_step: 7,
        status: "complete",
        assessment_end_date: "2027-01-05",
      })
    );
    expect(await screen.findByText("✓ Assessment complete")).toBeInTheDocument();
  });

  it("stays on the step and says why when the save fails, and can try again", async () => {
    patch.mockRejectedValueOnce(new Error("Not allowed"));
    open(6);
    fireEvent.click(screen.getByText("Continue →"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Not allowed");
    expect(screen.queryByText("✓ Assessment complete")).toBeNull();

    fireEvent.click(screen.getByText("Continue →"));
    expect(await screen.findByText("✓ Assessment complete")).toBeInTheDocument();
    expect(patch).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("does not change when a finished assessment is opened again", () => {
    open(7);
    fireEvent.click(screen.getByText("← Back"));
    fireEvent.click(screen.getByText("Continue →"));
    expect(patch).not.toHaveBeenCalled();
  });
});
