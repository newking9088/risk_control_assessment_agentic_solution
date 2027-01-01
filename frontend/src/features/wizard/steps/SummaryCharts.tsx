import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

export interface Part {
  name: string;
  value: number;
}

export const CHART_COLORS: Record<string, string> = {
  Low: "#16a34a",
  Medium: "#d97706",
  High: "#ea580c",
  "Very High": "#dc2626",
  Effective: "#16a34a",
  "Moderately Effective": "#d97706",
  Ineffective: "#dc2626",
  Preventive: "#2563eb",
  Detective: "#7c3aed",
  Corrective: "#0891b2",
  Directive: "#475569",
};

export const colorOf = (name: string) => CHART_COLORS[name] ?? "#94a3b8";

interface SliceLabel {
  cx: number;
  cy: number;
  midAngle: number;
  outerRadius: number;
  name: string;
  value: number;
}

/** The name and count of a section, written beside it. */
function sliceLabel({ cx, cy, midAngle, outerRadius, name, value }: SliceLabel) {
  const angle = (-midAngle * Math.PI) / 180;
  const x = cx + (outerRadius + 24) * Math.cos(angle);
  const y = cy + (outerRadius + 24) * Math.sin(angle);
  const anchor = Math.abs(x - cx) < 12 ? "middle" : x > cx ? "start" : "end";
  return (
    <text x={x} y={y} textAnchor={anchor} dominantBaseline="central" fontSize={11} fill="#334155">
      <tspan x={x} dy="-0.45em" fontWeight={700}>{name}</tspan>
      <tspan x={x} dy="1.25em" fill="#64748b">{value}</tspan>
    </text>
  );
}

/** A donut with each section named, and the total in the middle. */
export function Donut({ title, unit, parts }: { title: string; unit: string; parts: Part[] }) {
  const total = parts.reduce((sum, part) => sum + part.value, 0);
  const description = parts.map((part) => `${part.name}: ${part.value}`).join(", ");
  return (
    <figure style={{ margin: 0 }} aria-label={`${title}. ${description}`}>
      <figcaption>{title}</figcaption>
      <div style={{ position: "relative" }}>
        <ResponsiveContainer width="100%" height={230}>
          <PieChart>
            <Pie data={parts} dataKey="value" nameKey="name" cx="50%" cy="50%"
              innerRadius={42} outerRadius={64} startAngle={90} endAngle={-270}
              label={sliceLabel} isAnimationActive={false}>
              {parts.map((part) => <Cell key={part.name} fill={colorOf(part.name)} />)}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
        <div aria-hidden="true" style={{ position: "absolute", inset: 0, display: "flex",
          flexDirection: "column", alignItems: "center", justifyContent: "center",
          pointerEvents: "none" }}>
          <strong style={{ fontSize: "1.4rem", lineHeight: 1 }}>{total}</strong>
          <span style={{ fontSize: "0.68rem", color: "#64748b" }}>{unit}</span>
        </div>
      </div>
    </figure>
  );
}
