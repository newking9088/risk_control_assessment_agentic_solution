import { createRoute, useNavigate } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, useRef, useEffect } from "react";
import { ClipboardList, Clock, CheckCircle2, AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { Route as RootRoute } from "./__root";
import { NEW_ASSESSMENT, TopNav } from "@/features/wizard/TopNav";
import { RatingBadge } from "@/components/RatingBadge";
import { ChatWidget } from "@/features/chat/ChatWidget";
import { SettingsDrawer } from "@/features/settings/SettingsDrawer";
import { CollaboratorPanel } from "@/features/collaborate/CollaboratorPanel";
import styles from "./assessments.module.scss";

const SUGGESTED_NAMES = [
  "Contact Center",
  "Account Opening",
  "Online Checkout",
  "Refunds and Returns",
  "Seller Onboarding",
  "Claims Intake",
  "Policy Servicing",
  "Payments Processing",
  "Consumer Lending",
  "Digital Channels",
];

export const Route = createRoute({
  getParentRoute: () => RootRoute,
  path: "/assessments",
  component: AssessmentsPage,
});

interface Assessment {
  id: string;
  title: string;
  status: string;
  current_step: number;
  created_at: string;
  updated_at?: string;
  assessment_date?: string;
  owner?: string;
  business_unit?: string;
  inherent_risk_rating?: string;
  controls_effectiveness_rating?: string;
  residual_risk_rating?: string;
  unit_id?: string;
  taxonomy_scope?: string;
  risk_sources?: string[];
  collaborator_count?: number;
}

type FilterTab = "all" | "draft" | "in_progress" | "complete" | "archived" | "shared";

const PAGE_SIZE = 10;

function shortId(id: string) {
  return `AU-${id.replace(/-/g, "").slice(0, 6).toUpperCase()}`;
}

function calcProgress(a: Assessment): number {
  if (a.status === "complete") return 100;
  return Math.round(Math.min(((a.current_step - 1) / 6) * 100, 99));
}

function fmtDate(d?: string | null): string {
  if (!d) return "—";
  // A date without a time is read as UTC, which is the day before in the Americas.
  return new Date(d.length === 10 ? `${d}T00:00` : d).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function AssessmentsPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [filter, setFilter] = useState<FilterTab>("all");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [createOpen, setCreateOpen] = useState(
    () => window.location.hash === `#${NEW_ASSESSMENT}`
  );
  const [newTitle, setNewTitle] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  // Edit modal state
  const [editTarget, setEditTarget] = useState<Assessment | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editUnitId, setEditUnitId] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);

  // Collaborate modal (separate, triggered from Actions column)
  const [collaborateTarget, setCollaborateTarget] = useState<Assessment | null>(null);

  useEffect(() => {
    // Drop the marker, so that a reload does not open the dialog again.
    if (window.location.hash === `#${NEW_ASSESSMENT}`) navigate({ to: "/assessments", replace: true });
  }, [navigate]);

  useEffect(() => {
    if (createOpen) setTimeout(() => inputRef.current?.focus(), 50);
  }, [createOpen]);

  function openEdit(a: Assessment) {
    setEditTarget(a);
    setEditTitle(a.title);
    setEditUnitId(a.unit_id ?? shortId(a.id));
    setConfirmDelete(false);
  }

  function closeEdit() {
    setEditTarget(null);
    setConfirmDelete(false);
  }

  const { data: all = [], isLoading } = useQuery<Assessment[]>({
    queryKey: ["assessments", filter === "shared" ? "shared" : "all"],
    queryFn: () =>
      api
        .get(filter === "shared" ? "/api/v1/assessments?shared_with_me=true" : "/api/v1/assessments")
        .then((r) => r.json()),
    // The assessment pages change these values, so read them again on every visit.
    refetchOnMount: "always",
  });

  const create = useMutation({
    mutationFn: (title: string) =>
      api.post("/api/v1/assessments", { title }).then((r) => r.json()),
    onSuccess: (a: Assessment) => {
      qc.invalidateQueries({ queryKey: ["assessments"] });
      navigate({ to: "/assessments/$id/wizard", params: { id: a.id } });
    },
  });

  const rename = useMutation({
    mutationFn: ({ id, title, unit_id }: { id: string; title: string; unit_id: string }) =>
      api.patch(`/api/v1/assessments/${id}`, { title, unit_id }).then(r => r.json()),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assessments"] });
      closeEdit();
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) =>
      api.delete(`/api/v1/assessments/${id}`).then(r => r.ok ? {} : r.json()),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assessments"] });
      closeEdit();
    },
  });

  function handleNew() {
    setNewTitle("");
    create.reset();
    setCreateOpen(true);
  }

  function handleCreate() {
    const name = newTitle.trim();
    if (!name || create.isPending) return;
    create.mutate(name);
  }

  // Stats
  const inProgressCount = all.filter((a) => a.status === "in_progress").length;
  const completedCount = all.filter((a) => a.status === "complete").length;
  const highCriticalCount = all.filter((a) => {
    const r = (a.inherent_risk_rating ?? "").toLowerCase().replace(/[\s_]+/g, "");
    return r === "veryhigh" || r === "critical" || r === "high";
  }).length;

  // Tab counts — "all" excludes archived; archived only visible under "Recently Deleted"
  const active = all.filter((a) => a.status !== "archived");
  const tabCounts: Record<FilterTab, number> = {
    all: active.length,
    draft: active.filter((a) => a.status === "draft").length,
    in_progress: active.filter((a) => a.status === "in_progress").length,
    complete: active.filter((a) => a.status === "complete").length,
    archived: all.filter((a) => a.status === "archived").length,
    shared: active.length, // the list holds these only while this tab is open
  };

  // Filtered rows
  const filtered = all.filter((a) => {
    const matchesFilter =
      filter === "archived"
        ? a.status === "archived"
        : filter === "shared"
        ? true // backend handles the filter
        : a.status !== "archived" && (filter === "all" || a.status === filter);
    const matchesSearch =
      !search || a.title.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageData = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const statusLabel: Record<string, string> = {
    draft: "Not Started",
    in_progress: "In Progress",
    complete: "Completed",
    review: "Review",
    archived: "Archived",
  };

  return (
    <div className={styles.page}>
      <TopNav
        onCreateNew={handleNew}
        createPending={create.isPending}
        onSettingsOpen={() => setSettingsOpen(true)}
      />

      <div className={styles.body}>
        <div className={styles.pageHeader}>
          <div>
            <h1 className={styles.pageTitle}>Assessment Dashboard</h1>
            <p className={styles.pageSubtitle}>
              Monitor and manage risk and control assessments across all business units
            </p>
          </div>
        </div>

        {/* Stats row */}
        <div className={styles.statsRow}>
          <div className={styles.statCard}>
            <div className={styles.statIconTotal} style={{ color: "var(--fra-stat-total)" }}><ClipboardList size={18} /></div>
            <div>
              <div className={styles.statValue}>{active.length}</div>
              <div className={styles.statLabel}>Total Assessments</div>
            </div>
          </div>
          <div className={styles.statCard}>
            <div className={styles.statIconProgress} style={{ color: "var(--fra-stat-progress)" }}><Clock size={18} /></div>
            <div>
              <div className={styles.statValue}>{inProgressCount}</div>
              <div className={styles.statLabel}>In Progress</div>
            </div>
          </div>
          <div className={styles.statCard}>
            <div className={styles.statIconComplete} style={{ color: "var(--fra-stat-complete)" }}><CheckCircle2 size={18} /></div>
            <div>
              <div className={styles.statValue}>{completedCount}</div>
              <div className={styles.statLabel}>Completed</div>
            </div>
          </div>
          <div className={styles.statCard}>
            <div className={styles.statIconAlert} style={{ color: "var(--fra-stat-alert)" }}><AlertTriangle size={18} /></div>
            <div>
              <div className={styles.statValue}>{highCriticalCount}</div>
              <div className={styles.statLabel}>High / Very High</div>
            </div>
          </div>
        </div>

        {/* Table section */}
        <div className={styles.tableSection}>
          <div className={styles.sectionTitle}>Assessment Units</div>

          <div className={styles.tableToolbar}>
            <div className={styles.filterTabs}>
              {(
                [
                  ["all", "All"],
                  ["draft", "Not Started"],
                  ["in_progress", "In Progress"],
                  ["complete", "Completed"],
                  ["shared", "Shared with me"],
                  ["archived", "Recently Deleted"],
                ] as [FilterTab, string][]
              ).map(([tab, label]) => (
                <button
                  key={tab}
                  className={`${styles.filterTab} ${filter === tab ? styles.filterTabActive : ""}`}
                  onClick={() => {
                    setFilter(tab);
                    setPage(1);
                  }}
                >
                  {label}
                  <span className={styles.filterCount}>{tab !== "shared" || filter === "shared" ? `(${tabCounts[tab]})` : ""}</span>
                </button>
              ))}
            </div>
            <div className={styles.tableControls}>
              <span className={styles.unitCount}>{filtered.length} units</span>
              <input
                className={styles.search}
                type="text"
                placeholder="Search assessment units..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </div>
          </div>

          {isLoading ? (
            <div className={styles.loadingState}>Loading assessments…</div>
          ) : all.length === 0 ? (
            <div className={styles.emptyState}>
              <div className={styles.emptyIcon}>📋</div>
              <h3>No assessments yet</h3>
              <p>Create your first risk and control assessment to get started.</p>
              <button
                onClick={handleNew}
                disabled={create.isPending}
                className={styles.newBtn}
              >
                + Create New Assessment
              </button>
            </div>
          ) : (
            <>
              <div className={styles.tableWrapper}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th>AU ID</th>
                      <th>Assessment Unit</th>
                      <th>Status</th>
                      <th>Progress</th>
                      <th>Inherent Risk Rating</th>
                      <th>Controls Effectiveness Rating</th>
                      <th>Residual Risk Rating</th>
                      <th>Start Date</th>
                      <th>End Date</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pageData.map((a) => {
                      const pct = calcProgress(a);
                      return (
                        <tr
                          key={a.id}
                          className={styles.tableRow}
                          onClick={() =>
                            navigate({
                              to: "/assessments/$id/wizard",
                              params: { id: a.id },
                            })
                          }
                        >
                          <td className={styles.auId}>{a.unit_id || shortId(a.id)}</td>
                          <td className={styles.auName}>{a.title}</td>
                          <td>
                            <RatingBadge
                              value={a.status}
                              type="status"
                              label={statusLabel[a.status] ?? a.status}
                            />
                          </td>
                          <td>
                            <div className={styles.progressCell}>
                            <div className={styles.progressTrack}>
                              <div
                                className={styles.progressFill}
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                            <span className={styles.progressPct}>{pct}%</span>
                            </div>
                          </td>
                          <td>
                            <RatingBadge
                              value={a.inherent_risk_rating}
                              type="risk"
                            />
                          </td>
                          <td>
                            <RatingBadge
                              value={a.controls_effectiveness_rating}
                              type="control"
                            />
                          </td>
                          <td>
                            <RatingBadge
                              value={a.residual_risk_rating}
                              type="risk"
                            />
                          </td>
                          <td className={styles.dateCell}>
                            {fmtDate(a.assessment_date ?? a.created_at)}
                          </td>
                          <td className={styles.dateCell}>
                            {a.status === "complete"
                              ? fmtDate(a.updated_at)
                              : "—"}
                          </td>
                          <td onClick={(e) => e.stopPropagation()} style={{ whiteSpace: "nowrap" }}>
                            <button
                              className={styles.colBtn}
                              title="Collaborate"
                              onClick={() => setCollaborateTarget(a)}
                            >
                              👥
                              {(a.collaborator_count ?? 0) > 0 && (
                                <span className={styles.colBadge}>{a.collaborator_count}</span>
                              )}
                            </button>
                            <button
                              className={styles.editBtn}
                              title="Actions"
                              onClick={() => openEdit(a)}
                            >
                              ⋯
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className={styles.pagination}>
                <span className={styles.paginationInfo}>
                  Showing {Math.min((page - 1) * PAGE_SIZE + 1, filtered.length)}–
                  {Math.min(page * PAGE_SIZE, filtered.length)} of {filtered.length}
                </span>
                <div className={styles.paginationControls}>
                  <button
                    className={styles.pageBtn}
                    disabled={page === 1}
                    onClick={() => setPage((p) => p - 1)}
                  >
                    Previous
                  </button>
                  <span className={styles.pageNum}>{page}</span>
                  <span className={styles.pageOf}>of {totalPages}</span>
                  <button
                    className={styles.pageBtn}
                    disabled={page === totalPages}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      <footer className={styles.footer}>
        Risk &amp; Control Assessment Platform
      </footer>

      <ChatWidget />
      <SettingsDrawer open={settingsOpen} onClose={() => setSettingsOpen(false)} />

      {/* ── Edit Assessment Modal ── */}
      {editTarget && (
        <div className={styles.modalOverlay} onClick={closeEdit}>
          <div className={styles.editModal} onClick={e => e.stopPropagation()}>
            <div className={styles.editModalHeader}>
              <h2 className={styles.modalTitle}>Edit Assessment Unit</h2>
              <button className={styles.editModalClose} onClick={closeEdit}>✕</button>
            </div>

            {/* Details */}
            <div className={styles.editSection}>
              <div className={styles.editSectionTitle}>Details</div>
              <label className={styles.editLabel}>Assessment Unit Name</label>
              <input
                className={styles.modalInput}
                value={editTitle}
                onChange={e => setEditTitle(e.target.value)}
                placeholder="e.g. Contact Center"
              />
              <label className={styles.editLabel}>AU ID</label>
              <input
                className={styles.modalInput}
                value={editUnitId}
                onChange={e => setEditUnitId(e.target.value)}
                placeholder="e.g. AU-001"
              />
              <div className={styles.editActions}>
                <button className={styles.modalCancelBtn} onClick={closeEdit}>Cancel</button>
                <button
                  className={styles.modalCreateBtn}
                  disabled={!editTitle.trim() || rename.isPending}
                  onClick={() => rename.mutate({ id: editTarget.id, title: editTitle.trim(), unit_id: editUnitId.trim() })}
                >
                  {rename.isPending ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </div>

            {/* Collaborate */}
            <div className={styles.editSection}>
              <div className={styles.editSectionTitle}>Collaborate</div>
              <CollaboratorPanel assessmentId={editTarget.id} />
            </div>

            {/* Danger Zone */}
            <div className={styles.editDanger}>
              <div className={styles.editSectionTitle} style={{ color: "#dc2626" }}>Danger Zone</div>
              {!confirmDelete ? (
                <>
                  <p className={styles.editSectionDesc}>Permanently remove this assessment unit from the dashboard.</p>
                  <button className={styles.dangerBtn} onClick={() => setConfirmDelete(true)}>
                    Delete Assessment Unit
                  </button>
                </>
              ) : (
                <div className={styles.confirmRow}>
                  <span className={styles.confirmText}>Are you sure? This cannot be undone.</span>
                  <button className={styles.modalCancelBtn} onClick={() => setConfirmDelete(false)}>Cancel</button>
                  <button
                    className={styles.dangerBtnConfirm}
                    disabled={remove.isPending}
                    onClick={() => remove.mutate(editTarget.id)}
                  >
                    {remove.isPending ? "Deleting…" : "Yes, Delete"}
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Collaborate Modal ── */}
      {collaborateTarget && (
        <div className={styles.modalOverlay} onClick={() => setCollaborateTarget(null)}>
          <div className={styles.editModal} onClick={(e) => e.stopPropagation()}>
            <div className={styles.editModalHeader}>
              <h2 className={styles.modalTitle}>Collaborate — {collaborateTarget.title}</h2>
              <button className={styles.editModalClose} onClick={() => setCollaborateTarget(null)}>✕</button>
            </div>
            <div className={styles.editSection}>
              <CollaboratorPanel assessmentId={collaborateTarget.id} />
            </div>
          </div>
        </div>
      )}

      {/* ── Create Assessment Modal ── */}
      {createOpen && (
        <div className={styles.modalOverlay} onClick={() => setCreateOpen(false)}>
          <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
            <h2 className={styles.modalTitle}>New Assessment Unit</h2>
            <p className={styles.modalSubtitle}>
              Enter the name of the business unit or process being assessed.
            </p>
            <input
              ref={inputRef}
              className={styles.modalInput}
              type="text"
              placeholder="e.g. Contact Center, Online Checkout, Claims Intake…"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") handleCreate(); if (e.key === "Escape") setCreateOpen(false); }}
            />
            {create.isError && (
              <p role="alert" className={styles.modalError}>
                The assessment was not created. {create.error.message}
              </p>
            )}
            <div className={styles.modalSuggestLabel}>Suggested names</div>
            <div className={styles.modalSuggestions}>
              {SUGGESTED_NAMES.map((n) => (
                <button
                  key={n}
                  type="button"
                  className={styles.modalSuggestChip}
                  onClick={() => setNewTitle(n)}
                >
                  {n}
                </button>
              ))}
            </div>
            <div className={styles.modalActions}>
              <button type="button" className={styles.modalCancelBtn} onClick={() => setCreateOpen(false)}>
                Cancel
              </button>
              <button
                type="button"
                className={styles.modalCreateBtn}
                disabled={!newTitle.trim() || create.isPending}
                onClick={handleCreate}
              >
                {create.isPending ? "Creating…" : "Create Assessment"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
