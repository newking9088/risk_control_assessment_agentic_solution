import { renderHook, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";

vi.mock("@/lib/api", () => ({ api: { post: vi.fn() } }));

import { api } from "@/lib/api";
import { usePresence } from "@/features/collaborate/usePresence";

describe("usePresence", () => {
  it("says once that the person is here, not after every reply", async () => {
    const post = api.post as ReturnType<typeof vi.fn>;
    post.mockImplementation(() => Promise.resolve({ json: () => Promise.resolve([{ user_id: "u1" }]) }));
    // A new object on each render, as the page does.
    const { result } = renderHook(() => usePresence("a1", { id: "u1", name: "analyst" }));
    await waitFor(() => expect(result.current.activeUsers).toHaveLength(1));
    await new Promise((resolve) => setTimeout(resolve, 100));
    expect(post).toHaveBeenCalledTimes(1);
  });
});
