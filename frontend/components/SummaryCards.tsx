import type { MtoSummary } from "@/lib/types";

export default function SummaryCards({ summary }: { summary: MtoSummary }) {
  const cards = [
    { label: "Pipe length", value: `${summary.total_pipe_length_m} m` },
    { label: "Fittings", value: summary.fittings },
    { label: "Flanges", value: summary.flanges },
    { label: "Valves", value: summary.valves },
    { label: "Gaskets", value: summary.gaskets },
    { label: "Bolt sets", value: summary.bolt_sets },
    { label: "Field welds", value: summary.field_welds },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
      {cards.map((card) => (
        <div key={card.label} className="rounded-lg border border-slate-200 bg-white p-3 text-center shadow-sm">
          <p className="text-lg font-bold text-slate-900">{card.value}</p>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{card.label}</p>
        </div>
      ))}
    </div>
  );
}
