import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import styles from "./steps/Step.module.scss";

interface Props {
  assessmentId: string;
  /** The last part of the address, such as "risk-applicability". */
  step: string;
  label: string;
  /** Asked before answers that are already there are replaced. */
  replaces?: boolean;
  disabled?: boolean;
  onDone?: () => void;
}

/** Ask the model for a first answer to this step. A person then reviews it. */
export function SuggestButton({ assessmentId, step, label, replaces, disabled, onDone }: Props) {
  const qc = useQueryClient();
  const run = useMutation({
    mutationFn: () => api.post(`/api/v1/agent/${step}`, { assessment_id: assessmentId }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["risks", assessmentId] });
      await qc.invalidateQueries({ queryKey: ["controls", assessmentId] });
      onDone?.();
    },
  });

  return (
    <div className={styles.suggest}>
      {run.isError && <span role="alert" className={styles.suggestError}>{run.error.message}</span>}
      <button
        type="button"
        className={styles.suggestBtn}
        disabled={disabled || run.isPending}
        onClick={() => {
          if (!replaces || window.confirm("Replace the answers that are already here?")) run.mutate();
        }}
      >
        <Sparkles size={14} />
        {run.isPending ? "Working…" : label}
      </button>
    </div>
  );
}
