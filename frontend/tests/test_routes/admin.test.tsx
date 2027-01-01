import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

vi.mock("@/lib/auth", () => ({ getSession: vi.fn() }));
vi.mock("@/lib/api", () => ({
  api: { get: vi.fn().mockResolvedValue({ json: async () => ({ total: 0, users: [] }) }) },
}));
vi.mock("@tanstack/react-router", () => ({
  createRoute: vi.fn(() => ({})),
  createRootRouteWithContext: () => () => ({}),
}));
vi.mock("@/features/wizard/TopNav", () => ({ TopNav: () => null }));
vi.mock("@/features/admin/TabUsers", () => ({ TabUsers: () => null }));

import { getSession } from "@/lib/auth";
import { api } from "@/lib/api";
import { AdminPage } from "@/routes/admin";

function open(role: string) {
  (getSession as ReturnType<typeof vi.fn>).mockResolvedValue({ role });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AdminPage />
    </QueryClientProvider>
  );
}

describe("AdminPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("refuses a delivery lead and asks the server for nothing", async () => {
    open("delivery_lead");
    expect(await screen.findByText("Access Denied")).toBeInTheDocument();
    expect(api.get).not.toHaveBeenCalled();
  });

  it("loads the users for an admin", async () => {
    open("admin");
    await vi.waitFor(() => expect(api.get).toHaveBeenCalled());
    expect(screen.queryByText("Access Denied")).not.toBeInTheDocument();
  });
});
