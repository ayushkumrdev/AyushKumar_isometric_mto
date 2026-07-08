"use client";

import { useEffect, useState } from "react";
import { csvUrl, processedImageUrl, xlsxUrl } from "@/lib/api";
import type { DetectionBox, JobResponse } from "@/lib/types";
import MtoTable from "./MtoTable";
import SummaryCards from "./SummaryCards";

interface Props {
  job: JobResponse;
  previewUrl: string | null;
  fileType: string;
}

export default function ResultsView({ job, previewUrl, fileType }: Props) {
  const result = job.result!;
  const meta = result.drawing_meta;
  const metaFields = [
    { label: "Line number", value: meta.line_number },
    { label: "Drawing no", value: meta.drawing_no },
    { label: "Revision", value: meta.revision },
    { label: "NPS", value: meta.nps },
    { label: "Material class", value: meta.material_class },
    { label: "Service", value: meta.service },
  ];

  return (
    <div className="space-y-5">
      {result.source === "mock" && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <span className="font-bold">Sample result.</span> No GEMINI_API_KEY is configured on the
          backend, so this is the bundled sample MTO — not an extraction of your drawing.
        </div>
      )}
      {result.warnings
        .filter((w) => !w.startsWith("MOCK DATA"))
        .map((warning, index) => (
          <div key={index} className="rounded-lg border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm text-slate-700">
            {warning}
          </div>
        ))}

      <SummaryCards summary={result.summary} />

      <div className="grid gap-5 lg:grid-cols-[2fr_3fr]">
        <div className="space-y-5">
          <DrawingCard
            jobId={job.job_id}
            filename={job.filename}
            previewUrl={previewUrl}
            fileType={fileType}
            detections={result.detections}
          />

          <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">Drawing metadata</h2>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              {metaFields.map((field) => (
                <div key={field.label}>
                  <dt className="text-xs text-slate-500">{field.label}</dt>
                  <dd className="font-medium text-slate-800">{field.value ?? "—"}</dd>
                </div>
              ))}
            </dl>
          </section>
        </div>

        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Material Take-Off ({result.items.length} items)
            </h2>
            <div className="flex gap-2">
              <a
                href={csvUrl(job.job_id)}
                download
                className="rounded-md bg-sky-700 px-4 py-2 text-sm font-medium text-white hover:bg-sky-800"
              >
                Download CSV
              </a>
              <a
                href={xlsxUrl(job.job_id)}
                download
                className="rounded-md border border-sky-700 bg-white px-4 py-2 text-sm font-medium text-sky-700 hover:bg-sky-50"
              >
                Excel
              </a>
            </div>
          </div>
          <MtoTable items={result.items} />
          <p className="text-xs text-slate-500">
            Source: {result.source === "gemini" ? "AI vision extraction" : "sample pipeline"} · Confidence is
            model-reported per item; verify low-confidence rows against the drawing.
          </p>
        </section>
      </div>
    </div>
  );
}

const BOX_COLORS: Record<string, string> = {
  PIPE: "border-sky-500",
  FITTING: "border-violet-500",
  FLANGE: "border-amber-500",
  VALVE: "border-rose-500",
  GASKET: "border-emerald-500",
  BOLT: "border-teal-500",
  SUPPORT: "border-slate-500",
  INSTRUMENT: "border-indigo-500",
  OTHER: "border-slate-400",
};

function DetectionImage({
  jobId,
  detections,
  showBoxes,
  showLabels,
  onError,
}: {
  jobId: string;
  detections: DetectionBox[];
  showBoxes: boolean;
  showLabels: boolean;
  onError?: () => void;
}) {
  return (
    <div className="relative">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={processedImageUrl(jobId)}
        alt="Processed isometric drawing"
        className="w-full"
        onError={onError}
      />
      {showBoxes &&
        detections.map((det, index) => {
          const [y0, x0, y1, x1] = det.box_2d;
          return (
            <div
              key={index}
              title={det.label}
              className={`group absolute rounded-sm border-2 ${BOX_COLORS[det.category] ?? BOX_COLORS.OTHER}`}
              style={{
                top: `${y0 / 10}%`,
                left: `${x0 / 10}%`,
                height: `${(y1 - y0) / 10}%`,
                width: `${(x1 - x0) / 10}%`,
              }}
            >
              <span
                className={`absolute -top-4 left-0 whitespace-nowrap rounded bg-slate-800/90 px-1 text-[10px] font-medium leading-4 text-white ${
                  showLabels ? "block" : "hidden group-hover:block"
                }`}
              >
                {det.label}
              </span>
            </div>
          );
        })}
    </div>
  );
}

function DrawingCard({
  jobId,
  filename,
  previewUrl,
  fileType,
  detections,
}: {
  jobId: string;
  filename: string;
  previewUrl: string | null;
  fileType: string;
  detections: DetectionBox[];
}) {
  const [showBoxes, setShowBoxes] = useState(true);
  const [expanded, setExpanded] = useState(false);
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => {
    if (!expanded) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setExpanded(false);
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [expanded]);

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Drawing</h2>
        <div className="flex items-center gap-3">
          {detections.length > 0 && !imageFailed && (
            <label className="flex shrink-0 cursor-pointer items-center gap-2 whitespace-nowrap text-xs font-medium text-slate-600">
              <input
                type="checkbox"
                checked={showBoxes}
                onChange={(e) => setShowBoxes(e.target.checked)}
                className="h-3.5 w-3.5 accent-sky-700"
              />
              AI detections ({detections.length})
            </label>
          )}
          {!imageFailed && (
            <button
              onClick={() => setExpanded(true)}
              className="flex shrink-0 items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
              </svg>
              Expand
            </button>
          )}
        </div>
      </div>

      {!imageFailed ? (
        <button
          onClick={() => setExpanded(true)}
          className="block w-full cursor-zoom-in overflow-hidden rounded border border-slate-200"
          title="Click to expand"
        >
          <DetectionImage
            jobId={jobId}
            detections={detections}
            showBoxes={showBoxes}
            showLabels={false}
            onError={() => setImageFailed(true)}
          />
        </button>
      ) : previewUrl ? (
        fileType === "application/pdf" ? (
          <embed src={previewUrl} type="application/pdf" className="h-96 w-full rounded border border-slate-200" />
        ) : (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={previewUrl} alt="Uploaded isometric drawing" className="w-full rounded border border-slate-200" />
        )
      ) : (
        <p className="text-sm text-slate-500">Preview unavailable.</p>
      )}
      <p className="mt-2 truncate text-xs text-slate-500">{filename}</p>

      {expanded && !imageFailed && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/80 p-4 sm:p-8"
          onClick={() => setExpanded(false)}
        >
          <div
            className="max-h-full w-full max-w-6xl overflow-auto rounded-lg bg-white p-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between">
              <p className="text-sm font-semibold text-slate-700">
                {filename} — AI detections ({detections.length})
              </p>
              <div className="flex items-center gap-3">
                <label className="flex cursor-pointer items-center gap-2 whitespace-nowrap text-xs font-medium text-slate-600">
                  <input
                    type="checkbox"
                    checked={showBoxes}
                    onChange={(e) => setShowBoxes(e.target.checked)}
                    className="h-3.5 w-3.5 accent-sky-700"
                  />
                  Show boxes
                </label>
                <button
                  onClick={() => setExpanded(false)}
                  className="rounded-md border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Close (Esc)
                </button>
              </div>
            </div>
            <DetectionImage jobId={jobId} detections={detections} showBoxes={showBoxes} showLabels />
          </div>
        </div>
      )}
    </section>
  );
}
