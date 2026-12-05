import { auth } from "./auth.js";

const DEFAULT_TENANT_ID = "00000000-0000-0000-0000-000000000001";

// Local-development seed accounts only. Override any password with an env var;
// never use these defaults outside a local environment.
const env = (name: string, fallback: string) => process.env[name] || fallback;

const SEED_USERS = [
  { email: "admin@example.com",    password: env("SEED_ADMIN_PASSWORD", "Admin@1234"),     role: "admin" },
  { email: "analyst@example.com",  password: env("SEED_ANALYST_PASSWORD", "Analyst1234!"), role: "analyst" },
  { email: "lead@example.com",     password: env("SEED_LEAD_PASSWORD", "Lead1234!"),       role: "delivery_lead" },
  { email: "viewer@example.com",   password: env("SEED_VIEWER_PASSWORD", "Viewer1234!"),   role: "viewer" },
];

for (const u of SEED_USERS) {
  try {
    await auth.api.signUpEmail({
      body: {
        email: u.email,
        password: u.password,
        name: u.email.split("@")[0],
        role: u.role,
        tenantId: DEFAULT_TENANT_ID,
      },
    });
    console.log(`Created ${u.email}`);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    console.log(`Skipped ${u.email}: ${msg}`);
  }
}
