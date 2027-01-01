import { Link, useNavigate } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, useRef, useEffect } from "react";
import { LayoutDashboard, Settings, ShieldCheck, GitBranch, BookOpen, Building2, Plus, LogOut } from "lucide-react";
import { api } from "@/lib/api";
import { getSession, signOut } from "@/lib/auth";
import { NotificationBell } from "@/features/notifications/NotificationBell";
import styles from "./TopNav.module.scss";

const SETTINGS_ROLES = new Set(["delivery_lead", "admin"]);
const ADMIN_ROLES    = new Set(["delivery_lead", "admin"]);

/** The dashboard opens its dialog for a new assessment when the address ends in this. */
export const NEW_ASSESSMENT = "new";

interface Props {
  assessmentTitle?: string;
  onCreateNew?: () => void;
  createPending?: boolean;
  onSettingsOpen?: () => void;
  children?: React.ReactNode;
}

export function TopNav({ assessmentTitle, onCreateNew, createPending, onSettingsOpen, children }: Props) {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const { data: session } = useQuery({
    queryKey: ["session"],
    queryFn: getSession,
    staleTime: 60_000,
  });

  const { data: settings } = useQuery<{ demo_mode?: boolean }>({
    queryKey: ["settings", "demo"],
    queryFn: () => api.get("/api/v1/settings").then((r) => r.json()),
    enabled: Boolean(session),
    staleTime: Infinity,
  });

  const initials = session?.email
    ? session.email.slice(0, 2).toUpperCase()
    : "?";

  const canOpenSettings = session?.role ? SETTINGS_ROLES.has(session.role) : false;
  const canCreate       = session?.role !== "viewer";
  const canViewAdmin    = session?.role ? ADMIN_ROLES.has(session.role)    : false;

  async function handleLogout() {
    await signOut();
    // The next person to sign in must not see what this one loaded.
    qc.clear();
    navigate({ to: "/login" });
  }

  // Close dropdown on outside click
  useEffect(() => {
    function handler(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  return (
    <header className={styles.nav}>
      <div className={styles.brand}>
        <div className={styles.logo}>RCA</div>
        <div className={styles.brandText}>
          <span className={styles.brandName}>Risk &amp; Control</span>
          <span className={styles.brandSub}>Assessment Platform</span>
        </div>
      </div>

      <nav className={styles.tabs}>
        <Link to="/assessments" className={styles.tab} activeProps={{ className: `${styles.tab} ${styles.tabActive}` }}>
          <LayoutDashboard size={15} strokeWidth={1.75} />
          Assessment Dashboard
        </Link>

        {canCreate && (
          <button
            className={`${styles.tab} ${styles.tabPrimary}`}
            onClick={onCreateNew ?? (() => navigate({ to: "/assessments", hash: NEW_ASSESSMENT }))}
            disabled={createPending}
          >
            <Plus size={15} strokeWidth={2} />
            Create New Assessment
          </button>
        )}

        <Link to="/controls" className={styles.tab} activeProps={{ className: `${styles.tab} ${styles.tabActive}` }}>
          <ShieldCheck size={15} strokeWidth={1.75} />
          Controls Library
        </Link>
        <Link to="/taxonomy" className={styles.tab} activeProps={{ className: `${styles.tab} ${styles.tabActive}` }}>
          <GitBranch size={15} strokeWidth={1.75} />
          Taxonomy
        </Link>
        <Link to="/methodology" className={styles.tab} activeProps={{ className: `${styles.tab} ${styles.tabActive}` }}>
          <BookOpen size={15} strokeWidth={1.75} />
          Methodology
        </Link>
        {canViewAdmin && (
          <Link to="/admin" className={styles.tab} activeProps={{ className: `${styles.tab} ${styles.tabActive}` }}>
            <Building2 size={15} strokeWidth={1.75} />
            Administration
          </Link>
        )}
      </nav>

      {settings?.demo_mode && (
        <span className={styles.demo} title="Fixed rules answer in place of a language model. See demo/model.py.">
          Demo: no language model
        </span>
      )}

      {assessmentTitle && (
        <div className={styles.assessmentLabel} title={assessmentTitle}>
          {assessmentTitle}
        </div>
      )}

      {children}
      <NotificationBell userId={session?.userId ?? null} />

      {canOpenSettings && onSettingsOpen && (
        <button
          className={styles.settingsBtn}
          onClick={onSettingsOpen}
          title="Settings & Preferences"
        >
          <Settings size={18} strokeWidth={1.75} />
        </button>
      )}

      {/* User avatar + dropdown */}
      <div className={styles.userArea} ref={dropdownRef}>
        <button
          className={styles.avatar}
          onClick={() => setDropdownOpen((o) => !o)}
          title={session?.email ?? "Account"}
        >
          {initials}
        </button>

        {dropdownOpen && (
          <div className={styles.dropdown}>
            {session?.email && (
              <div className={styles.dropdownEmail}>{session.email}</div>
            )}
            <div className={styles.dropdownDivider} />
            <button
              className={`${styles.dropdownItem} ${styles.dropdownItemDanger}`}
              onClick={handleLogout}
            >
              <LogOut size={14} strokeWidth={1.75} /> Logout
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
