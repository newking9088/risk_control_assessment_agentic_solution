import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("@/lib/auth", () => ({
  getSession: vi.fn(),
  signIn: vi.fn(),
}));

const mockNavigate = vi.fn();
vi.mock("@tanstack/react-router", () => ({
  createRoute: vi.fn(() => ({})),
  createRootRouteWithContext: () => () => ({}),
  useNavigate: () => mockNavigate,
}));

import { signIn } from "@/lib/auth";
import { LoginPage } from "@/routes/login";

const mockSignIn = signIn as ReturnType<typeof vi.fn>;

async function submit(email: string, password: string) {
  const user = userEvent.setup();
  render(<LoginPage />);
  await user.type(screen.getByLabelText("Email address"), email);
  await user.type(screen.getByLabelText("Password"), password);
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("LoginPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("signs in with what was typed and opens the assessments", async () => {
    mockSignIn.mockResolvedValueOnce({});
    await submit("analyst@example.com", "example-password");
    expect(mockSignIn).toHaveBeenCalledWith("analyst@example.com", "example-password");
    expect(mockNavigate).toHaveBeenCalledWith({ to: "/assessments" });
  });

  it("shows an error and stays on the page when sign-in fails", async () => {
    mockSignIn.mockRejectedValueOnce(new Error("Invalid email or password. Please try again."));
    await submit("analyst@example.com", "wrong");
    expect(await screen.findByText(/Invalid email or password/)).toBeInTheDocument();
    expect(mockNavigate).not.toHaveBeenCalled();
  });
});
