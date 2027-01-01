import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, it, expect, vi } from "vitest";

vi.mock("@/lib/api", () => ({
  api: { get: vi.fn(), patch: vi.fn(), post: vi.fn() },
}));

import { api } from "@/lib/api";
import { StepQuestionnaire } from "@/features/wizard/steps/StepQuestionnaire";

function setup({ onValidChange = vi.fn(), aiAnswers = null as Record<string, string> | null } = {}) {
  const reply = { json: () => Promise.resolve({}), ok: true };
  (api.get as ReturnType<typeof vi.fn>).mockResolvedValue(reply);
  (api.patch as ReturnType<typeof vi.fn>).mockResolvedValue(reply);
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      aiAnswers
        ? { status: 200, ok: true, json: () => Promise.resolve({ answers: aiAnswers, rationale: {} }) }
        : { status: 404, ok: false }
    )
  );
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <StepQuestionnaire assessmentId="a1" onValidChange={onValidChange} />
    </QueryClientProvider>
  );
  return onValidChange;
}

describe("StepQuestionnaire — structure", () => {
  it("renders the heading and the question categories", () => {
    setup();
    expect(screen.getByText("Step 2: Questionnaire")).toBeInTheDocument();
    for (const category of ["Entity/Customer Exposure", "Channel Exposure", "Process Exposure"]) {
      expect(screen.getByText(category)).toBeInTheDocument();
    }
  });

  it("opens the first category, with a yes and a no for each question", () => {
    setup();
    expect(screen.getAllByText("Yes").length).toBeGreaterThan(0);
    expect(screen.getAllByText("No").length).toBe(screen.getAllByText("Yes").length);
  });

  it("shows the questions of every category on Expand All", () => {
    setup();
    const before = screen.getAllByText("Yes").length;
    fireEvent.click(screen.getByText("Expand All"));
    expect(screen.getAllByText("Yes").length).toBeGreaterThan(before);
  });
});

describe("StepQuestionnaire — answers", () => {
  it("cannot continue until something is answered", () => {
    const onValidChange = setup();
    expect(onValidChange).toHaveBeenLastCalledWith(false);
  });

  it("says that the analysis is running while there are no AI answers", async () => {
    setup();
    expect(await screen.findByText("Running QA Analysis…")).toBeInTheDocument();
  });

  it("fills in the AI answers, saves them, and lets the person continue", async () => {
    const onValidChange = setup({ aiAnswers: { Q1: "yes", Q2: "no" } });
    await waitFor(() => expect(onValidChange).toHaveBeenLastCalledWith(true));
    expect(api.patch).toHaveBeenCalledWith("/api/v1/assessments/a1", expect.anything());
  });
});
