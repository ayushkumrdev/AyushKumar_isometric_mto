import type { MtoItem } from "@/lib/types";

const CATEGORY_STYLES: Record<string, string> = {
  PIPE: "bg-sky-100 text-sky-800",
  FITTING: "bg-violet-100 text-violet-800",
  FLANGE: "bg-amber-100 text-amber-800",
  VALVE: "bg-rose-100 text-rose-800",
  GASKET: "bg-emerald-100 text-emerald-800",
  BOLT: "bg-teal-100 text-teal-800",
  SUPPORT: "bg-slate-200 text-slate-700",
  INSTRUMENT: "bg-indigo-100 text-indigo-800",
  OTHER: "bg-slate-100 text-slate-600",
};

function ConfidenceBadge({ value }: { value: number }) {
  const percent = Math.round(value * 100);
  const style =
    value >= 0.85
      ? "bg-emerald-100 text-emerald-800"
      : value >= 0.6
        ? "bg-amber-100 text-amber-800"
        : "bg-red-100 text-red-800";
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-semibold ${style}`}>
      {percent}%
    </span>
  );
}

export default function MtoTable({ items }: { items: MtoItem[] }) {
  if (items.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-slate-500">
        No material items were extracted from this drawing.
      </div>
    );
  }
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white shadow-sm">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
          <tr>
            <th className="px-3 py-2.5">#</th>
            <th className="px-3 py-2.5">Category</th>
            <th className="px-3 py-2.5">Description</th>
            <th className="px-3 py-2.5">Size</th>
            <th className="px-3 py-2.5">Sch / Rating</th>
            <th className="px-3 py-2.5">Material</th>
            <th className="px-3 py-2.5">Ends</th>
            <th className="px-3 py-2.5 text-right">Qty</th>
            <th className="px-3 py-2.5">Unit</th>
            <th className="px-3 py-2.5 text-right">Length (m)</th>
            <th className="px-3 py-2.5">Conf.</th>
            <th className="px-3 py-2.5">Remarks</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((item) => (
            <tr key={item.item_no} className="hover:bg-slate-50">
              <td className="px-3 py-2 font-mono text-slate-500">{item.item_no}</td>
              <td className="px-3 py-2">
                <span className={`inline-block rounded px-2 py-0.5 text-xs font-semibold ${CATEGORY_STYLES[item.category] ?? CATEGORY_STYLES.OTHER}`}>
                  {item.category}
                </span>
              </td>
              <td className="min-w-44 px-3 py-2 font-medium text-slate-800">{item.description}</td>
              <td className="px-3 py-2 whitespace-nowrap">{item.size_nps || "—"}</td>
              <td className="px-3 py-2 whitespace-nowrap">{item.schedule_rating ?? "—"}</td>
              <td className="px-3 py-2 whitespace-nowrap">{item.material_spec ?? "—"}</td>
              <td className="px-3 py-2">{item.end_type ?? "—"}</td>
              <td className="px-3 py-2 text-right font-medium">{item.quantity}</td>
              <td className="px-3 py-2">{item.unit}</td>
              <td className="px-3 py-2 text-right">{item.length_m ?? "—"}</td>
              <td className="px-3 py-2">
                <ConfidenceBadge value={item.confidence} />
              </td>
              <td className="min-w-64 px-3 py-2 text-xs leading-relaxed text-slate-500">{item.remarks || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
