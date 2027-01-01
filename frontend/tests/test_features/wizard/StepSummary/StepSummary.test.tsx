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

const card = (rating: string | null, headline = "Headline", titles: string[] = []) => ({
  rating,
  headline,
  rule: "The rule.",
  drivers_label: titles.length ? `Rated ${rating}` : "",
  drivers: titles.map((title) => ({ title, detail: `why ${title}` })),
  spread: rating ? [{ name: rating, value: 1 }] : [],
});

const row = (id: string, name: string, inherent: string, control: string | null, residual: string) => ({
  id, name, inherent, control, residual,
  l1: "External Fraud", category: "Category", likelihood: "Likely", impact: "High",
});

const summary = {
  inherent: card("Very High", "1 of 2 risks is rated High or Very High.", ["A", "B", "C", "D", "E"]),
  control: card("Moderately Effective"),
  residual: card("Very High"),
  control_types: [{ name: "Detective", value: 1 }],
  counts: { risks: 2, controls: 2, high_inherent: 1, weak_control_risks: 1 },
  rows: [
    row("r1", "Payment Fraud", "Very High", "Moderately Effective", "Very High"),
    row("r2", "Late Filing", "Medium", null, "Low"),
  ],
};

const empty = {
  inherent: card(null), control: card(null), residual: card(null), control_types: [],
  counts: { risks: 0, controls: 0, high_inherent: 0, weak_control_risks: 0 },
  rows: [],
};

function setup({ withData = true, onValidChange = vi.fn() } = {}) {
  (api.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    expect(url).toBe("/api/v1/assessments/a1/summary");
    return Promise.resolve({ json: () => Promise.resolve(withData ? summary : empty), ok: true });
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

  it("shows each risk before and after its controls", async () => {
    setup();
    await screen.findByText("Payment Fraud");
    expect(await ratings("Payment Fraud")).toEqual(["Very High", "Moderately Effective", "Very High"]);
    expect(await ratings("Late Filing")).toEqual(["Medium", "Not Assessed", "Low"]);
  });

  it("says what decides a rating, with the rest folded away", async () => {
    setup();
    const inherent = await screen.findByRole("region", { name: "Inherent Risk" });
    expect(within(inherent).getByText(/1 of 2 risks is rated/)).toBeInTheDocument();
    expect(within(inherent).getByText("why A")).toBeVisible();
    expect(within(inherent).getByText("2 more")).toBeInTheDocument();
    expect(within(inherent).getByText("why E")).not.toBeVisible();
  });

  it("links to the PDF report", async () => {
    setup();
    const link = await screen.findByRole("link", { name: /Download PDF report/ });
    expect(link).toHaveAttribute("href", "/api/v1/assessments/a1/report.pdf");
  });

  it("saves the ratings to the assessment once", async () => {
    setup();
    await waitFor(() => expect(api.patch).toHaveBeenCalled());
    expect(api.patch).toHaveBeenCalledTimes(1);
    expect(api.patch).toHaveBeenCalledWith("/api/v1/assessments/a1", {
      inherent_risk_rating: "Very High",
      controls_effectiveness_rating: "Moderately Effective",
      residual_risk_rating: "Very High",
    });
  });

  it("saves nothing and says so when no risk applies", async () => {
    const onValidChange = setup({ withData: false });
    expect(await screen.findByText(/No applicable risks found/)).toBeInTheDocument();
    expect(api.patch).not.toHaveBeenCalled();
    expect(onValidChange).toHaveBeenCalledWith(true);
  });
});
