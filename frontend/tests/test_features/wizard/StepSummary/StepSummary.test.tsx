import { render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, describe, it, expect, vi } from "vitest";

vi.mock("@/lib/api", () => ({
  api: { get: vi.fn(), patch: vi.fn() },
}));

// The charts need a real browser layout, which the test browser does not have.
vi.mock("recharts", () => {
  const Box = ({ children }: { children?: React.ReactNode }) => <div>{children}</div>;
  return { PieChart: Box, Pie: Box, ResponsiveContainer: Box, Cell: () => null, Tooltip: () => null, Legend: () => null };
});

import { api } from "@/lib/api";
import { StepSummary } from "@/features/wizard/steps/StepSummary";

function risk(id: string, name: string, likelihood: number | null, impact: number | null, applicable = true) {
  return {
    id,
    name,
    applicable,
    category: "Category",
    source: id === "r1" ? "EXT" : "INT",
    taxonomy_risk_id: null,
    likelihood_score: likelihood,
    financial_impact: impact,
    regulatory_impact: null,
    legal_impact: null,
    customer_impact: null,
    reputational_impact: null,
  };
}

const risks = [
  risk("r1", "Payment Fraud", 4, 4), // Very High before controls
  risk("r2", "Late Filing", 2, 2), // Medium before controls
  risk("r3", "Ruled Out Risk", 4, 4, false),
];

const controls = [
  { id: "c1", risk_id: "r1", name: "Monitoring", type: "Detective", overall_effectiveness: "Moderately Effective" },
  { id: "c2", risk_id: "r2", name: "Calendar", type: "Preventive", overall_effectiveness: "Effective" },
];

function setup({ withData = true, onValidChange = vi.fn() } = {}) {
  (api.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    const body = !withData ? [] : url.endsWith("/risks") ? risks : controls;
    return Promise.resolve({ json: () => Promise.resolve(body), ok: true });
  });
  (api.patch as ReturnType<typeof vi.fn>).mockResolvedValue({ json: () => Promise.resolve({}), ok: true });
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <StepSummary assessmentId="a1" onValidChange={onValidChange} />
    </QueryClientProvider>
  );
  return onValidChange;
}

async function ratings(name: string) {
  const row = (await screen.findByText(name)).closest("tr")!;
  return within(row).getAllByRole("cell").slice(3).map((cell) => cell.textContent);
}

describe("StepSummary", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("rates each risk before and after its controls", async () => {
    setup();
    await waitFor(async () =>
      expect(await ratings("Payment Fraud")).toEqual(["Very High", "Moderately Effective", "Very High"])
    );
    expect(await ratings("Late Filing")).toEqual(["Medium", "Effective", "Low"]);
  });

  it("leaves out risks that do not apply", async () => {
    setup();
    await screen.findByText("Payment Fraud");
    expect(screen.queryByText("Ruled Out Risk")).toBeNull();
  });

  it("saves the worst ratings to the assessment once", async () => {
    setup();
    await waitFor(() => expect(api.patch).toHaveBeenCalled());
    expect(api.patch).toHaveBeenCalledTimes(1);
    expect(api.patch).toHaveBeenCalledWith(
      "/api/v1/assessments/a1",
      expect.objectContaining({ inherent_risk_rating: "Very High" })
    );
  });

  it("saves nothing and says so when no risk applies", async () => {
    const onValidChange = setup({ withData: false });
    expect(await screen.findByText(/No applicable risks found/)).toBeInTheDocument();
    expect(api.patch).not.toHaveBeenCalled();
    expect(onValidChange).toHaveBeenCalledWith(true);
  });
});
