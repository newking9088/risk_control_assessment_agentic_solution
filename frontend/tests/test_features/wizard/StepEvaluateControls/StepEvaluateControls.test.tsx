import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("@/lib/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}));

import { api } from "@/lib/api";
import { StepEvaluateControls } from "@/features/wizard/steps/StepEvaluateControls";

const mockRisks = [
  {
    id: "r1",
    name: "Fraud Risk",
    category: "Financial",
    source: "EXT",
    inherent_likelihood: "high",
    inherent_impact: "critical",
    applicable: true,
  },
  {
    id: "r2",
    name: "Compliance Risk",
    category: "Regulatory",
    source: "INT",
    inherent_likelihood: "medium",
    inherent_impact: "medium",
    applicable: true,
  },
  {
    id: "r3",
    name: "Ruled Out Risk",
    category: "Other",
    source: "INT",
    inherent_likelihood: null,
    inherent_impact: null,
    applicable: false,
  },
];

const mockControls = [
  {
    id: "c1",
    risk_id: "r1",
    name: "Transaction Monitoring",
    control_ref: "CT-001",
    type: "Detective",
    is_key: true,
    description: "Real-time transaction monitoring for fraud patterns",
    design_effectiveness: 3,
    operating_effectiveness: 3,
    overall_effectiveness: "Moderately Effective",
    rationale: "Some gaps in coverage",
  },
];

function setup(onValidChange = vi.fn()) {
  (api.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    if (url.includes("/controls")) {
      return Promise.resolve({ json: () => Promise.resolve(mockControls), ok: true });
    }
    return Promise.resolve({ json: () => Promise.resolve(mockRisks), ok: true });
  });

  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <StepEvaluateControls assessmentId="a1" onValidChange={onValidChange} />
    </QueryClientProvider>
  );
}

describe("StepEvaluateControls — structure", () => {
  it("renders Evaluate Controls heading", async () => {
    setup();
    expect(await screen.findByText("Step 5: Evaluate Controls")).toBeInTheDocument();
  });

  it("leaves out risks that do not apply", async () => {
    setup();
    await screen.findByText("Fraud Risk");
    expect(screen.queryByText("Ruled Out Risk")).toBeNull();
  });

  it("lists every applicable risk", async () => {
    setup();
    expect(await screen.findByText("Fraud Risk")).toBeInTheDocument();
    expect(await screen.findByText("Compliance Risk")).toBeInTheDocument();
  });
});

describe("StepEvaluateControls — control panel", () => {
  it("opens the first risk and shows its controls", async () => {
    setup();
    expect(await screen.findByText("Transaction Monitoring")).toBeInTheDocument();
  });

  it("shows key badge for key controls", async () => {
    setup();
    const row = (await screen.findByText("Transaction Monitoring")).closest("tr")!;
    expect(within(row).getByText("Key")).toBeInTheDocument();
  });

  it("shows control reference", async () => {
    setup();
    expect(await screen.findByText("CT-001")).toBeInTheDocument();
  });
});

describe("StepEvaluateControls — badge classes (no inline hex)", () => {
  it("inherent level badge uses Step.module.scss class not inline style", async () => {
    setup();
    await screen.findByText("Fraud Risk");
    const badges = document.querySelectorAll("[class*='badge']");
    badges.forEach((badge) => {
      expect((badge as HTMLElement).style.backgroundColor).toBe("");
      expect((badge as HTMLElement).style.color).toBe("");
    });
  });
});

describe("StepEvaluateControls — source tags", () => {
  it("labels an external risk", async () => {
    setup();
    expect(await screen.findByText("External")).toBeInTheDocument();
  });

  it("labels an internal risk", async () => {
    setup();
    expect(await screen.findByText("Insider")).toBeInTheDocument();
  });
});

describe("StepEvaluateControls — add control", () => {
  it("opens the form, and cancel closes it", async () => {
    setup();
    fireEvent.click(await screen.findByText("+ Link Control"));
    expect(screen.getByPlaceholderText("Control name *")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Cancel"));
    expect(screen.queryByPlaceholderText("Control name *")).toBeNull();
  });

  it("needs a name, then saves the control to the open risk", async () => {
    (api.post as ReturnType<typeof vi.fn>).mockResolvedValue({ json: () => Promise.resolve({}), ok: true });
    setup();
    fireEvent.click(await screen.findByText("+ Link Control"));
    expect(screen.getByText("+ Add")).toBeDisabled();
    fireEvent.change(screen.getByPlaceholderText("Control name *"), { target: { value: "Dual approval" } });
    fireEvent.click(screen.getByText("+ Add"));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "/api/v1/assessments/a1/controls",
        expect.objectContaining({ risk_id: "r1", name: "Dual approval" })
      )
    );
  });
});

describe("StepEvaluateControls — onValidChange", () => {
  it("calls onValidChange(true) when controls exist", async () => {
    const onValidChange = vi.fn();
    setup(onValidChange);
    await screen.findByText("Transaction Monitoring");
    expect(onValidChange).toHaveBeenCalledWith(true);
  });
});
