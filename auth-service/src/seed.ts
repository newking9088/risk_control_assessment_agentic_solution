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

const { internalAdapter, password } = await auth.$context;

for (const { email, role, password: plain } of SEED_USERS) {
  const fields = { role, tenantId: DEFAULT_TENANT_ID };
  const hash = await password.hash(plain);
  const found = await internalAdapter.findUserByEmail(email, { includeAccounts: true });
  const user = found?.user
    ?? (await internalAdapter.createUser({
      email, name: email.split("@")[0], emailVerified: true, ...fields,
    }, { method: "admin" }));

  if (found) await internalAdapter.updateUser(user.id, fields);
  if (found?.accounts.some((a) => a.providerId === "credential")) {
    await internalAdapter.updatePassword(user.id, hash);
  } else {
    await internalAdapter.linkAccount({
      userId: user.id, accountId: user.id, providerId: "credential", password: hash,
    });
  }
  console.log(`${found ? "Updated" : "Created"} ${email}`);
}
process.exit(0);
