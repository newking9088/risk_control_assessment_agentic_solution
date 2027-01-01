import { useEffect, useRef } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { AlertTriangle, ShieldCheck, TrendingDown, ClipboardList, Link2, ShieldOff, FileDown } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { StepProps } from "../WizardLayout";
import { Donut, colorOf, type Part } from "./SummaryCharts";
import styles from "./Step.module.scss";

// ── Types ─────────────────────────────────────────────────────
// The backend makes the summary, and the PDF report shows the same one.
interface Row {
  id: string;
  name: string;
  l1: string;
  category: string;
  likelihood: string | null;
  impact: string | null;
  inherent: string | null;
  control: string | null;
  residual: string | null;
}

interface RatingCard {
  rating: string | null;
  headline: string;
  rule: string;
  drivers_label: string;
  drivers: { title: string; detail: string }[];
  spread: Part[];
}

interface Summary {
  inherent: RatingCard;
  control: RatingCard;
  residual: RatingCard;
  control_types: Part[];
  counts: { risks: number; controls: number; high_inherent: number; weak_control_risks: number };
  rows: Row[];
}

const LEVEL_CLASS: Record<string, string> = {
  Low: styles.irScore1, Medium: styles.irScore2, High: styles.irScore3, "Very High": styles.irScore4,
};

const CONTROL_CLASS: Record<string, string> = {
  Effective: styles.rrEffEffective,
  "Moderately Effective": styles.rrEffPartial,
  Ineffective: styles.rrEffIneffective,
};

const levelClass = (rating: string | null) => LEVEL_CLASS[rating ?? ""] ?? styles.irScoreNull;
const controlClass = (rating: string | null) => CONTROL_CLASS[rating ?? ""] ?? styles.rrEffNull;

// ── Why a rating is what it is ────────────────────────────────
const SHOWN = 3;

function Reasoning({ card }: { card: RatingCard }) {
  const total = card.spread.reduce((sum, part) => sum + part.value, 0);
  const more = card.drivers.slice(SHOWN);
  const driver = (d: RatingCard["drivers"][number]) => (
    <li key={d.title}>
      <strong>{d.title}</strong>
      <span>{d.detail}</span>
    </li>
  );
  return (
    <div className={styles.smWhy}>
      <p className={styles.smWhyHeadline}>{card.headline}</p>
      {total > 0 && (
        <>
          <div className={styles.smWhyBar} aria-hidden="true">
            {card.spread.map((part) => (
              <span key={part.name} style={{ flex: part.value, background: colorOf(part.name) }} />
            ))}
          </div>
          <ul className={styles.smWhyKey}>
            {card.spread.map((part) => (
              <li key={part.name}>
                <i style={{ background: colorOf(part.name) }} />
                {part.value} {part.name}
              </li>
            ))}
          </ul>
        </>
      )}
      {card.drivers.length > 0 && (
        <>
          <h4 className={styles.smWhyLabel}>{card.drivers_label}</h4>
          <ul className={styles.smWhyDrivers}>{card.drivers.slice(0, SHOWN).map(driver)}</ul>
          {more.length > 0 && (
            <details className={styles.smWhyMore}>
              <summary>{more.length} more</summary>
              <ul className={styles.smWhyDrivers}>{more.map(driver)}</ul>
            </details>
          )}
        </>
      )}
      <p className={styles.smWhyRule}>Rule: {card.rule}</p>
    </div>
  );
}

// ── CSV export ────────────────────────────────────────────────
/** One cell. A spreadsheet runs text that starts with =, +, -, or @ as a formula. */
function csvCell(value: string | null): string {
  const text = value ?? "—";
  const inert = /^[=+\-@]/.test(text) ? `'${text}` : text;
  return `"${inert.replace(/"/g, '""')}"`;
}

function exportCSV(rows: Row[]) {
  const headers = ["L1 Risk", "L2 (Category)", "L3 (Name)", "Likelihood", "Overall Impact", "Inherent Rating", "Control Effectiveness", "Residual Rating"];
  const lines = rows.map((r) => [
    r.l1, r.category, r.name, r.likelihood, r.impact, r.inherent, r.control ?? "Not Assessed", r.residual,
  ]);
  const csv = [headers, ...lines].map((line) => line.map(csvCell).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = "data:text/csv;charset=utf-8," + encodeURIComponent(csv);
  a.download = "assessment_risk_register.csv";
  a.click();
}

const CARDS = [
  { key: "inherent", title: "Inherent Risk", Icon: AlertTriangle, icon: styles.smRatingIconInherent, badge: levelClass, missing: "Not Rated" },
  { key: "control", title: "Control Effectiveness", Icon: ShieldCheck, icon: styles.smRatingIconCtrl, badge: controlClass, missing: "Not Assessed" },
  { key: "residual", title: "Residual Risk", Icon: TrendingDown, icon: styles.smRatingIconResidual, badge: levelClass, missing: "Not Rated" },
] as const;

// ── Component ─────────────────────────────────────────────────
export function StepSummary({ assessmentId, onValidChange }: StepProps) {
  const path = `/api/v1/assessments/${assessmentId}`;
  const { data: summary, error } = useQuery<Summary>({
    queryKey: ["summary", assessmentId],
    queryFn: () => api.get(`${path}/summary`).then((r) => r.json()),
    refetchOnMount: "always", // an earlier step may have changed a rating
  });

  useEffect(() => { onValidChange(true); }, [onValidChange]);

  const ratingsSaved = useRef(false);
  const patchAssessment = useMutation({
    mutationFn: (body: Record<string, string>) => api.patch(path, body).then((r) => r.json()),
  });

  // Auto-save computed ratings back to the assessment record so the
  // dashboard shows up-to-date ratings without manual entry.
  useEffect(() => {
    if (ratingsSaved.current || !summary?.inherent.rating || !summary.residual.rating) return;
    ratingsSaved.current = true;
    patchAssessment.mutate({
      inherent_risk_rating:          summary.inherent.rating,
      controls_effectiveness_rating: summary.control.rating ?? "Not Assessed",
      residual_risk_rating:          summary.residual.rating,
    });
  }, [summary]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!summary) {
    return (
      <div className={styles.step}>
        <h2 className={styles.stepTitle}>Step 7: Assessment Summary</h2>
        <p className={styles.emptyState} role={error ? "alert" : "status"}>
          {error ? `The summary did not load: ${error.message}` : "Loading the summary…"}
        </p>
      </div>
    );
  }

  const { counts, rows } = summary;
  return (
    <div className={styles.step}>
      {/* ── Header ── */}
      <div className={styles.stepHeader}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
          <div>
            <h2 className={styles.stepTitle}>Step 7: Assessment Summary</h2>
            <p className={styles.stepDesc}>Review and finalize the assessment report.</p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="button" className={styles.smExportBtn} onClick={() => exportCSV(rows)}>
              ⬇ Export CSV
            </button>
            <a className={styles.smPdfBtn} href={`${path}/report.pdf`} download>
              <FileDown size={14} aria-hidden="true" /> Download PDF report
            </a>
          </div>
        </div>
      </div>

      {/* ── Top 3 Rating Cards ── */}
      <div className={styles.smRatingCards}>
        {CARDS.map(({ key, title, Icon, icon, badge, missing }) => (
          <section key={key} className={styles.smRatingCard} aria-label={title}>
            <div className={styles.smRatingCardTop}>
              <span className={clsx(styles.smRatingCardIconWrap, icon)}>
                <Icon size={13} />
              </span>
              <span className={styles.smRatingCardTypeLabel}>{title}</span>
            </div>
            <span className={clsx(styles.smRatingBadge, badge(summary[key].rating))}>
              {summary[key].rating ?? missing}
            </span>
            <Reasoning card={summary[key]} />
          </section>
        ))}
      </div>

      {/* ── Assessment Results ── */}
      <div className={styles.smResultsSection}>
        <h3 className={styles.smSectionTitle}>Assessment Results</h3>
        <div className={styles.smResultsGrid}>
          <div className={styles.smResultTile}>
            <ClipboardList size={26} className={styles.smResultIcon} />
            <div className={styles.smResultCount}>{counts.risks}</div>
            <div className={styles.smResultLabel}>Risks Evaluated</div>
          </div>
          <div className={styles.smResultTile}>
            <Link2 size={26} className={styles.smResultIcon} />
            <div className={styles.smResultCount}>{counts.controls}</div>
            <div className={styles.smResultLabel}>Controls Mapped</div>
          </div>
          <div className={clsx(styles.smResultTile, counts.high_inherent > 0 && styles.smResultTileDanger)}>
            <AlertTriangle size={26} className={clsx(styles.smResultIcon, counts.high_inherent > 0 && styles.smResultIconDanger)} />
            <div className={styles.smResultCount}>{counts.high_inherent}</div>
            <div className={styles.smResultLabel}>High / Very High Inherent</div>
          </div>
          <div className={clsx(styles.smResultTile, counts.weak_control_risks > 0 && styles.smResultTileDanger)}>
            <ShieldOff size={26} className={clsx(styles.smResultIcon, counts.weak_control_risks > 0 && styles.smResultIconDanger)} />
            <div className={styles.smResultCount}>{counts.weak_control_risks}</div>
            <div className={styles.smResultLabel}>Risks w/ Not Effective Controls</div>
          </div>
        </div>
      </div>

      {/* ── Visual Analytics ── */}
      {rows.length > 0 && (
        <div className={styles.smAnalyticsSection}>
          <h3 className={styles.smSectionTitle}>Visual Analytics</h3>
          <div className={styles.smChartsGrid}>
            <Donut title="Inherent risk" unit="risks" parts={summary.inherent.spread} />
            <Donut title="Controls by type" unit="controls" parts={summary.control_types} />
            <Donut title="Residual risk" unit="risks" parts={summary.residual.spread} />
          </div>
        </div>
      )}

      {/* ── Detailed Risk Ratings ── */}
      <div className={styles.smDetailSection}>
        <h3 className={styles.smSectionTitle}>Detailed Risk Ratings</h3>
        {rows.length === 0 ? (
          <p className={styles.emptyState}>No applicable risks found. Go back to Step 3.</p>
        ) : (
          <div className={styles.rrTableWrap}>
            <table className={styles.rrFlatTable}>
              <thead>
                <tr>
                  <th className={styles.rrThL1}>L1 Risk</th>
                  <th className={styles.rrThL2}>L2 Risk</th>
                  <th className={styles.rrThL3}>L3 Risk</th>
                  <th className={styles.rrThRating}>Inherent Risk<br />Rating</th>
                  <th className={styles.rrThRating}>Control<br />Effectiveness</th>
                  <th className={styles.rrThRating}>Residual Risk<br />Rating</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className={styles.rrFlatRow}>
                    <td className={styles.rrCellL1}>{r.l1}</td>
                    <td className={styles.rrCellL2}>{r.category}</td>
                    <td className={styles.rrCellL3}>{r.name}</td>
                    <td className={styles.rrCellRating}>
                      <span className={clsx(styles.rrPill, levelClass(r.inherent))}>{r.inherent ?? "—"}</span>
                    </td>
                    <td className={styles.rrCellRating}>
                      <span className={clsx(styles.rrPill, controlClass(r.control))}>{r.control ?? "Not Assessed"}</span>
                    </td>
                    <td className={styles.rrCellRating}>
                      <span className={clsx(styles.rrPill, levelClass(r.residual))}>{r.residual ?? "—"}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
