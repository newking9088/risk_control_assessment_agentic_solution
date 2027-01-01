// The rating rules, for showing a rating before it is saved. The backend owns them:
// backend/tests/test_rating_rules.py fails if ratingRules.json differs from its code.
import rules from "./ratingRules.json";

export const LEVELS = rules.levels;
export const LIKELIHOODS = rules.likelihood;
export const INHERENT_MATRIX = rules.inherentByImpactThenLikelihood;
export const RESIDUAL_MATRIX = rules.residualByControlThenInherent;

export type ControlRating = keyof typeof RESIDUAL_MATRIX;
// From weakest to strongest, so a position plus one is the saved score.
export const CONTROL_RATINGS: ControlRating[] = ["Ineffective", "Moderately Effective", "Effective"];

export interface ScoredRisk {
  likelihood_score: number | null;
  financial_impact: number | null;
  regulatory_impact: number | null;
  legal_impact: number | null;
  customer_impact: number | null;
  reputational_impact: number | null;
}

/** The label of a saved score, which counts from 1. */
export const levelName = (score: number | null) => (score === null ? null : LEVELS[score - 1] ?? null);

/** The highest impact counts. */
export function highest(impacts: (number | null | undefined)[]): number | null {
  const known = impacts.filter((v): v is number => typeof v === "number");
  return known.length > 0 ? Math.max(...known) : null;
}

export const overallImpact = (r: ScoredRisk) =>
  highest([r.financial_impact, r.regulatory_impact, r.legal_impact, r.customer_impact, r.reputational_impact]);

export function inherentRating(likelihood: number | null, impact: number | null): number | null {
  if (likelihood === null || impact === null) return null;
  const level = INHERENT_MATRIX[impact - 1]?.[likelihood - 1];
  return level ? LEVELS.indexOf(level) + 1 : null;
}

/** The weakest rated control counts. Returns null if no control has a rating. */
export function weakest(labels: (string | null | undefined)[]): ControlRating | null {
  return CONTROL_RATINGS.find((rating) => labels.includes(rating)) ?? null;
}

/** Without a rated control, code assumes "Moderately Effective", as the backend does. */
export function residualRating(inherent: number | null, control: ControlRating | null): number | null {
  if (inherent === null) return null;
  return LEVELS.indexOf(RESIDUAL_MATRIX[control ?? "Moderately Effective"][inherent - 1]) + 1;
}
