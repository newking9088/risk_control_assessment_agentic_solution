import { useEffect, useRef, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Upload, FileText, Trash2, CheckCircle2, AlertCircle,
  BarChart2, Users, GitBranch, FileSearch, Loader2,
  BookOpen, ShieldCheck, Check,
} from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { StepProps } from "../WizardLayout";
import styles from "./Step.module.scss";

interface Assessment {
  id: string; title: string; description: string; scope: string;
  assessment_date: string; owner: string; business_unit: string;
  unit_id?: string; taxonomy_scope?: string; risk_sources?: string[];
}

interface Doc {
  id: string; filename: string; mime_type: string;
  blob_size_bytes: number; uploaded_at: string; category: string;
}

interface Taxonomy {
  id: string; name: string; version: string;
  risk_count: number; active: boolean;
}

const SUPPORT_TYPES = [
  { category: "meeting_minutes",  title: "Meeting Minutes",       desc: "Workshop or kickoff meeting notes",    Icon: FileText    },
  { category: "process_desc",     title: "Process Descriptions",  desc: "Business process documentation",       Icon: FileSearch  },
  { category: "kpis_kris",        title: "KPIs / KRIs",          desc: "Key performance and risk indicators",  Icon: BarChart2   },
  { category: "process_maps",     title: "Process Maps",          desc: "Visual process flow diagrams",         Icon: GitBranch   },
  { category: "stakeholder_list", title: "Stakeholder List",      desc: "Assessment unit stakeholders",         Icon: Users       },
];

const SCOPE_OPTIONS = [
  { value: "internal", label: "Insider Threat",  desc: "Risks from employees, contractors, and privileged users" },
  { value: "external", label: "External Fraud",  desc: "Risks from customers, third parties, and cybercriminals" },
  { value: "both",     label: "Both",            desc: "Comprehensive coverage of insider and external fraud risks" },
];

function fmtBytes(b: number) {
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(2)} KB`;
  return `${(b / (1024 * 1024)).toFixed(2)} MB`;
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function StepPreparation({ assessmentId, onValidChange }: StepProps) {
  const qc = useQueryClient();
  const auRef   = useRef<HTMLInputElement>(null);
  const suppRef = useRef<Record<string, HTMLInputElement | null>>({});

  const { data } = useQuery<Assessment>({
    queryKey: ["assessment", assessmentId],
    queryFn: () => api.get(`/api/v1/assessments/${assessmentId}`).then((r) => r.json()),
  });

  const { data: documents = [] } = useQuery<Doc[]>({
    queryKey: ["documents", assessmentId],
    queryFn: () => api.get(`/api/v1/assessments/${assessmentId}/documents`).then((r) => r.json()),
  });

  const { data: taxonomies = [] } = useQuery<Taxonomy[]>({
    queryKey: ["taxonomies"],
    queryFn: () => api.get("/api/v1/taxonomy").then((r) => r.json()),
  });

  const [form, setForm] = useState({ title: "", unit_id: "", business_unit: "" });
  // Fields typed in since they were last saved. Loading the assessment again must not undo them.
  const unsaved = useRef<Set<keyof typeof form>>(new Set());
  const [taxonomyScope, setTaxonomyScope] = useState<string>("both");
  const [uploading, setUploading] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);

  // The newest taxonomy is used unless another one is chosen here.
  const usable = taxonomies.filter((t) => t.active && t.risk_count > 0);
  const chosen = usable.find((t) => data?.risk_sources?.includes(t.id)) ?? usable[0];

  useEffect(() => {
    if (data) {
      const keep = unsaved.current;
      setForm((f) => ({
        title:         keep.has("title")         ? f.title         : data.title         ?? "",
        unit_id:       keep.has("unit_id")       ? f.unit_id       : data.unit_id       ?? "",
        business_unit: keep.has("business_unit") ? f.business_unit : data.business_unit ?? "",
      }));
      setTaxonomyScope(data.taxonomy_scope ?? "both");
    }
  }, [data]);  

  useEffect(() => {
    onValidChange(form.title.trim().length > 0 && form.business_unit.trim().length > 0);
  }, [form, onValidChange]);

  const save = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      api.patch(`/api/v1/assessments/${assessmentId}`, body).then((r) => r.json()),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["assessment", assessmentId] }),
  });

  function type(field: keyof typeof form, value: string) {
    unsaved.current.add(field);
    setForm((f) => ({ ...f, [field]: value }));
  }

  function saveField(field: keyof typeof form) {
    const value = form[field];
    save.mutateAsync({ [field]: value }).then(
      () => setForm((f) => {
        if (f[field] === value) unsaved.current.delete(field);
        return f;
      }),
      () => {}, // still unsaved, so the text stays
    );
  }

  const deleteDoc = useMutation({
    mutationFn: (docId: string) =>
      api.delete(`/api/v1/assessments/${assessmentId}/documents/${docId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", assessmentId] }),
  });

  async function triggerAnalysisPipeline() {
    setAnalyzing(true);
    try {
      await api.post(`/api/v1/assessments/${assessmentId}/ao-overview`, {});
      await api.post(`/api/v1/assessments/${assessmentId}/qa-run`, {});
      qc.invalidateQueries({ queryKey: ["qa-answers", assessmentId] });
    } catch {
      // Non-blocking — user can still answer manually in Step 2
    } finally {
      setAnalyzing(false);
    }
  }

  async function uploadFile(file: File, category: string) {
    setUploading(category);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(
        `/api/v1/upload?assessment_id=${assessmentId}&category=${category}`,
        { method: "POST", credentials: "include", body: fd },
      );
      if (!res.ok) throw new Error(await res.text());
      qc.invalidateQueries({ queryKey: ["documents", assessmentId] });
      if (category === "au_description") {
        triggerAnalysisPipeline();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setUploading(null);
    }
  }

  function pickFile(ref: React.RefObject<HTMLInputElement | null>) {
    ref.current?.click();
  }

  function onAuChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) uploadFile(f, "au_description");
    e.target.value = "";
  }

  function onSuppChange(cat: string, e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) uploadFile(f, cat);
    e.target.value = "";
  }

  function handleScopeClick(value: string) {
    setTaxonomyScope(value);
    save.mutate({ taxonomy_scope: value });
  }

  const auDocs   = documents.filter((d) => d.category === "au_description" || !d.category);
  const suppDocs = (cat: string) => documents.filter((d) => d.category === cat);

  return (
    <div className={styles.step}>
      <div className={styles.stepHeader}>
        <h2 className={styles.stepTitle}>Step 1: Prepare an Assessment</h2>
        <p className={styles.stepDesc}>Set up the assessment parameters and upload the supporting documents</p>
      </div>

      {/* ── Top two-column layout ── */}
      <div className={styles.prepLayout}>

        {/* Left: Assessment Unit Details */}
        <div className={clsx(styles.card, styles.prepCard)}>
          <div className={styles.prepCardHeader}>
            <span className={styles.prepCardTitle}>
              <FileText size={14} strokeWidth={2.2} className={styles.prepCardIcon} />
              Assessment Unit Details
            </span>
            <span className={styles.required}>*</span>
          </div>

          <div className={styles.prepFieldStack}>
            <div>
              <label className={styles.label}>
                Assessment Unit ID <span className={styles.required}>*</span>
              </label>
              <input
                className={styles.input}
                value={form.unit_id}
                onChange={(e) => type("unit_id", e.target.value)}
                onBlur={() => saveField("unit_id")}
                placeholder="e.g. UNIT-001"
              />
            </div>

            <div>
              <label className={styles.label}>
                Assessment Unit Name <span className={styles.required}>*</span>
              </label>
              <input
                className={styles.input}
                value={form.title}
                onChange={(e) => type("title", e.target.value)}
                onBlur={() => saveField("title")}
                placeholder="e.g. Online Checkout Fraud Review"
              />
            </div>

            <div>
              <label className={styles.label}>
                Line of Business <span className={styles.required}>*</span>
              </label>
              <input
                className={styles.input}
                value={form.business_unit}
                onChange={(e) => type("business_unit", e.target.value)}
                onBlur={() => saveField("business_unit")}
                placeholder="e.g. Commerce"
              />
            </div>
          </div>
        </div>

        {/* Right: AU Description upload */}
        <div className={clsx(styles.card, styles.prepCard)}>
          <div className={styles.prepCardHeader}>
            <span className={styles.prepCardTitle}>
              AU Description and Business Process Details
            </span>
            <span className={styles.required}>*</span>
            <input
              ref={auRef}
              type="file"
              accept=".pdf,.doc,.docx,.xls,.xlsx"
              style={{ display: "none" }}
              onChange={onAuChange}
            />
            <button
              type="button"
              className={styles.prepUploadBtn}
              onClick={() => pickFile(auRef)}
              disabled={uploading === "au_description"}
            >
              {uploading === "au_description"
                ? <Loader2 size={13} className={styles.prepSpinner} />
                : <Upload size={13} />}
              Upload
            </button>
          </div>

          {auDocs.length > 0 && (
            <p className={styles.prepFileCount}>{auDocs.length} file{auDocs.length !== 1 ? "s" : ""} uploaded</p>
          )}

          <div className={styles.prepFileList}>
            {auDocs.map((doc) => (
              <div key={doc.id} className={styles.prepFileRow}>
                <FileText size={14} className={styles.prepFileIcon} />
                <div className={styles.prepFileMeta}>
                  <span className={styles.prepFileName}>{doc.filename}</span>
                  <span className={styles.prepFileSizeDt}>
                    {fmtBytes(doc.blob_size_bytes)} · {fmtDate(doc.uploaded_at)}
                  </span>
                </div>
                <button
                  type="button"
                  className={styles.prepFileDelete}
                  onClick={() => deleteDoc.mutate(doc.id)}
                  title="Remove"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>

          {auDocs.length > 0 && (
            <div className={styles.prepFileStatus}>
              {analyzing ? (
                <>
                  <Loader2 size={13} className={styles.prepSpinner} />
                  Analyzing document — AI is generating AU profile &amp; questionnaire answers…
                </>
              ) : (
                <>
                  <CheckCircle2 size={13} className={styles.prepStatusIcon} />
                  Document analysis complete
                </>
              )}
            </div>
          )}

          {auDocs.length === 0 && uploading !== "au_description" && (
            <div className={styles.prepUploadPlaceholder}>
              <AlertCircle size={14} className={styles.prepPlaceholderIcon} />
              <span>No document uploaded yet. Upload the AU description to proceed.</span>
            </div>
          )}
        </div>
      </div>

      {/* ── Supporting Documents ── */}
      <div className={clsx(styles.card, styles.prepSupportCard)}>
        <div className={styles.prepSupportHeader}>
          <span className={styles.sectionTitle}>Supporting Documents</span>
          <p className={styles.prepSupportDesc}>
            Upload relevant documentation to enhance AI-assisted risk identification
          </p>
        </div>

        <div className={styles.prepDocGrid}>
          {SUPPORT_TYPES.map(({ category, title, desc, Icon }) => {
            const docs = suppDocs(category);
            const isUploading = uploading === category;
            return (
              <button
                key={category}
                type="button"
                className={clsx(styles.prepDocTile, docs.length > 0 && styles.prepDocTileUploaded)}
                onClick={() => suppRef.current[category]?.click()}
                disabled={isUploading}
              >
                <input
                  ref={(el) => { suppRef.current[category] = el; }}
                  type="file"
                  accept=".pdf,.doc,.docx,.xls,.xlsx"
                  style={{ display: "none" }}
                  onChange={(e) => onSuppChange(category, e)}
                />
                <div className={styles.prepDocIconWrap}>
                  {isUploading
                    ? <Loader2 size={22} className={styles.prepSpinner} />
                    : <Icon size={22} strokeWidth={1.5} />}
                </div>
                <div className={styles.prepDocTileTitle}>{title}</div>
                <div className={styles.prepDocTileDesc}>{desc}</div>
                {docs.length > 0 && (
                  <div className={styles.prepDocBadge}>{docs.length}</div>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* ── Risk Assessment Focus ── */}
      <div className={clsx(styles.card, styles.prepFocusCard)}>
        <div className={styles.prepFocusHeading}>RISK ASSESSMENT FOCUS</div>

        {/* Step A: Risk taxonomy */}
        <div className={styles.prepFocusSection}>
          <div className={styles.prepFocusSectionLabel}>
            <BookOpen size={14} className={styles.prepFocusSectionIcon} />
            Risk taxonomy
          </div>
          <p className={styles.prepFocusSectionDesc}>
            Step 3 takes its risks from this list. Add another one on the Taxonomy page.
          </p>

          <div className={styles.prepSourceGrid}>
            {usable.length === 0 && <p>No taxonomy has been uploaded yet.</p>}
            {usable.map((t) => (
              <button
                key={t.id}
                type="button"
                aria-pressed={t.id === chosen?.id}
                className={clsx(styles.prepSourceCard, t.id === chosen?.id && styles.prepSourceCardActive)}
                onClick={() => save.mutate({ risk_sources: [t.id] })}
              >
                <div className={styles.prepSourceCardTop}>
                  <span className={clsx(styles.prepSourceTypeBadge, styles.prepBadgeTaxonomy)}>
                    {t.risk_count} risks
                  </span>
                  {t.id === chosen?.id && (
                    <span className={styles.prepSourceCheck}>
                      <Check size={11} strokeWidth={3} />
                    </span>
                  )}
                </div>
                <div className={styles.prepSourceName}>{t.name}</div>
              </button>
            ))}
          </div>
        </div>

        <div className={styles.prepFocusDivider} />

        {/* Step B: Risk Scope */}
        <div className={styles.prepFocusSection}>
          <div className={styles.prepFocusSectionLabel}>
            <ShieldCheck size={14} className={styles.prepFocusSectionIcon} />
            Risk Scope
          </div>
          <p className={styles.prepFocusSectionDesc}>
            Define which types of fraud risk this assessment will cover.
          </p>

          <div className={styles.prepScopeRow}>
            {SCOPE_OPTIONS.map((opt) => {
              const active = taxonomyScope === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  className={clsx(styles.prepScopeBtn, active && styles.prepScopeBtnActive)}
                  onClick={() => handleScopeClick(opt.value)}
                >
                  {active && <Check size={12} strokeWidth={3} className={styles.prepScopeCheck} />}
                  <span className={styles.prepScopeBtnLabel}>{opt.label}</span>
                  <span className={styles.prepScopeBtnDesc}>{opt.desc}</span>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
