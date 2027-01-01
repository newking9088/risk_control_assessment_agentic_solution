import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, describe, it, expect, vi } from "vitest";

vi.mock("@/lib/api", () => ({
  api: { get: vi.fn(), patch: vi.fn() },
}));

import { api } from "@/lib/api";
import { StepInherentRisk } from "@/features/wizard/steps/StepInherentRisk";

function risk(id: string, name: string, score: number | null, applicable = true) {
  return {
    id,
    name,
    applicable,
    category: "Category",
    source: id === "r1" ? "EXT" : "INT",
    taxonomy_risk_id: null,
    likelihood_score: score,
    financial_impact: score,
    regulatory_impact: score,
    legal_impact: score,
    customer_impact: score,
    reputational_impact: score,
    likelihood_rationale: null,
    financial_rationale: null,
    regulatory_rationale: null,
    legal_rationale: null,
    customer_rationale: null,
    reputational_rationale: null,
  };
}

const unrated = risk("r1", "Payment Fraud", null);
const rated = risk("r2", "Late Filing", 2);
const ruledOut = risk("r3", "Ruled Out Risk", null, false);

function setup(risks: unknown[] | "never loads") {
  (api.get as ReturnType<typeof vi.fn>).mockReturnValue(
    risks === "never loads"
      ? new Promise(() => {})
      : Promise.resolve({ json: () => Promise.resolve(risks), ok: true })
  );
  (api.patch as ReturnType<typeof vi.fn>).mockResolvedValue({ json: () => Promise.resolve({}), ok: true });
  const onValidChange = vi.fn();
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <StepInherentRisk assessmentId="a1" onValidChange={onValidChange} />
    </QueryClientProvider>
  );
  return onValidChange;
}

describe("StepInherentRisk", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // This once rendered without end, which froze the page.
  it("settles while the risks are still loading", () => {
    setup("never loads");
    expect(screen.getByText("Loading risks…")).toBeInTheDocument();
  });

  it("lists the applicable risks and counts the rated ones", async () => {
    setup([unrated, rated, ruledOut]);
    expect(await screen.findByText("1 / 2 rated")).toBeInTheDocument();
    expect(screen.queryByText("Ruled Out Risk")).toBeNull();
  });

  it("opens the first unrated risk", async () => {
    setup([rated, unrated]);
    expect(await screen.findByText("Inherent Risk: Pending")).toBeInTheDocument();
    expect(screen.getAllByText("Payment Fraud")).toHaveLength(2); // in the list and in the panel
  });

  it("works out the rating from the likelihood and the highest impact", async () => {
    setup([rated]);
    const card = (await screen.findAllByText("Late Filing"))[0].closest("button")!;
    await waitFor(() => expect(within(card).getByText("Medium")).toBeInTheDocument());
  });

  it("saves a new likelihood when the slider is released", async () => {
    setup([unrated]);
    await screen.findByText("Inherent Risk: Pending");
    const slider = screen.getAllByRole("slider")[0];
    fireEvent.change(slider, { target: { value: "4" } });
    fireEvent.mouseUp(slider);
    await waitFor(() =>
      expect(api.patch).toHaveBeenCalledWith("/api/v1/assessments/a1/risks/r1", { likelihood_score: 4 })
    );
  });

  it("lets the person continue only when every risk is rated", async () => {
    const partly = setup([unrated, rated]);
    await screen.findByText("1 / 2 rated");
    expect(partly).toHaveBeenLastCalledWith(false);
  });

  it("is complete when every risk is rated", async () => {
    const all = setup([rated]);
    await screen.findByText("1 / 1 rated");
    await waitFor(() => expect(all).toHaveBeenLastCalledWith(true));
  });
});
