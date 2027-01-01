const AUTH_BASE = "/api/auth";

export interface Session {
  id: string;
  userId: string;
  email: string;
  role: string;
  tenantId: string;
}

export async function getSession(): Promise<Session | null> {
  try {
    const res = await fetch(`${AUTH_BASE}/get-session`, { credentials: "include" });
    if (!res.ok) return null;
    const data = await res.json();
    if (!data?.user) return null;
    return {
      id: data.session.id,
      userId: data.user.id,
      email: data.user.email,
      role: data.user.role,
      tenantId: data.user.tenantId,
    };
  } catch {
    return null;
  }
}

/** Set the session cookie. The router then reads the session with getSession(). */
export async function signIn(email: string, password: string): Promise<void> {
  const res = await fetch(`${AUTH_BASE}/sign-in/email`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (res.status === 401) throw new Error("Invalid email or password. Please try again.");
  if (!res.ok) throw new Error("Sign-in is not available right now. Please try again later.");
}

export async function signOut(): Promise<void> {
  await fetch(`${AUTH_BASE}/sign-out`, { method: "POST", credentials: "include" });
}
