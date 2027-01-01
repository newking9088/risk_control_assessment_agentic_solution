/** The code and the name of a risk. Many taxonomies already put the code in the name. */
export function riskLabel(risk: { name: string; taxonomy_risk_id?: string | null }): string {
  const code = risk.taxonomy_risk_id;
  return !code || risk.name.startsWith(code) ? risk.name : `${code} - ${risk.name}`;
}
