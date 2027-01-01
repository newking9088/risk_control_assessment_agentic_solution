import { afterEach, describe, it, expect, vi } from "vitest";
import { getSession, signIn, signOut } from "@/lib/auth";

function answer(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: status < 400,
    status,
    json: () => Promise.resolve(body),
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

describe("signing in", () => {
  it("accepts the answer that the sign-in service gives, which has no session in it", async () => {
    const fetchMock = answer(200, { redirect: false, token: "t", user: { id: "u1" } });
    await expect(signIn("analyst@example.com", "example-password")).resolves.toBeUndefined();
    expect(fetchMock.mock.calls[0][0]).toBe("/api/auth/sign-in/email");
  });

  it("says that the password is wrong only when it is", async () => {
    answer(401, {});
    await expect(signIn("analyst@example.com", "wrong")).rejects.toThrow(/Invalid email or password/);
    answer(502, {});
    await expect(signIn("analyst@example.com", "right")).rejects.toThrow(/not available/);
  });
});

describe("the session", () => {
  it("has the role and tenant of the person", async () => {
    answer(200, { session: { id: "s1" }, user: { id: "u1", email: "a@example.com", role: "analyst", tenantId: "t1" } });
    expect(await getSession()).toEqual({ id: "s1", userId: "u1", email: "a@example.com", role: "analyst", tenantId: "t1" });
  });

  it("is null for someone who is not signed in", async () => {
    answer(200, null);
    expect(await getSession()).toBeNull();
  });

  it("ends at the sign-in service", async () => {
    const fetchMock = answer(200, { success: true });
    await signOut();
    expect(fetchMock).toHaveBeenCalledWith("/api/auth/sign-out", expect.objectContaining({ method: "POST" }));
  });
});
